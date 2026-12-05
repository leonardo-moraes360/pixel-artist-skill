"""Piloto do sintético de IA (v8): folhas "turnaround" de personagem em 4 vistas, SDXL + LoRA pixel-art-xl.

Diretriz e salvaguardas: docs/propostas/2026-12-03-sintetico-ia.md. Modelos: stabilityai/stable-diffusion-xl-base-1.0
(CreativeML OpenRAIL++-M) e nerijs/pixel-art-xl (CreativeML OpenRAIL-M); as duas licenças deixam usar as saídas.

Uso (de treino/): python ../experiments/ia_sintetico/gerar_turnaround.py --saida raw_ia/piloto --n 8 [--semente 0]
Grava <id>.png (saída crua da difusão) e <id>.json (prompt, semente, modelo, licença).
"""
import argparse, json, random, os, time
from pathlib import Path
import torch

BASE = 'stabilityai/stable-diffusion-xl-base-1.0'
LORA = 'nerijs/pixel-art-xl'
MODELO = 'ia:sdxl-base-1.0+pixel-art-xl'
FLUX = 'black-forest-labs/FLUX.1-schnell'

# vocabulário genérico (nada de franquia, marca ou artista)
RACAS = ['human', 'elf', 'dwarf', 'orc', 'goblin', 'halfling', 'lizardfolk', 'skeleton', 'catfolk', 'gnome']
SEXO = ['man', 'woman', 'young man', 'young woman', 'old man', 'old woman']
CLASSES = ['knight in plate armor', 'wizard with a staff', 'archer with a bow', 'merchant', 'blacksmith with apron',
           'farmer', 'priest in robes', 'thief in a hooded cloak', 'barbarian', 'town guard with spear',
           'noble in fancy clothes', 'sailor', 'hunter with fur cloak', 'monk', 'alchemist', 'bard with lute']
CORES = ['red', 'blue', 'green', 'purple', 'brown', 'black', 'white', 'yellow', 'teal', 'orange', 'grey']


def prompt(rng):
    r, s, c = rng.choice(RACAS), rng.choice(SEXO), rng.choice(CLASSES)
    c1, c2 = rng.sample(CORES, 2)
    desc = f'{r} {s}, {c}, {c1} and {c2} clothes'
    p = (f'pixel art, character turnaround sprite sheet of a {desc}, four views in a row: front view, left side view, '
         f'back view, right side view, full body, standing, same character, plain white background, '
         f'detailed 16-bit rpg sprite, clean outline')
    return desc, p


NEG = 'blurry, 3d render, photo, text, watermark, signature, frame, border, cropped, multiple characters, deformed'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--saida', required=True); ap.add_argument('--n', type=int, default=8)
    ap.add_argument('--semente', type=int, default=0); ap.add_argument('--passos', type=int, default=30)
    ap.add_argument('--largura', type=int, default=1536); ap.add_argument('--altura', type=int, default=1024)
    ap.add_argument('--modelo', choices=['sdxl', 'flux'], default='sdxl')
    a = ap.parse_args()
    out = Path(a.saida); out.mkdir(parents=True, exist_ok=True)
    if a.modelo == 'flux':
        # FLUX.1-schnell (Apache-2.0): 4 passos, sem guidance nem prompt negativo; offload para caber com folga em 32 GB
        from diffusers import FluxPipeline
        pipe = FluxPipeline.from_pretrained(FLUX, torch_dtype=torch.bfloat16); pipe.enable_model_cpu_offload()
        modelo, lic = 'ia:flux.1-schnell', 'Apache-2.0'
        gerar = lambda p, g: pipe(p, num_inference_steps=4, guidance_scale=0.0, width=a.largura, height=a.altura,
                                  max_sequence_length=256, generator=g).images[0]
    else:
        from diffusers import StableDiffusionXLPipeline
        pipe = StableDiffusionXLPipeline.from_pretrained(BASE, torch_dtype=torch.float16, variant='fp16', use_safetensors=True).to('cuda')
        pipe.load_lora_weights(LORA)
        modelo, lic = MODELO, 'CreativeML OpenRAIL++-M (base) + OpenRAIL-M (LoRA)'
        gerar = lambda p, g: pipe(p, negative_prompt=NEG, num_inference_steps=a.passos, guidance_scale=6.0,
                                  width=a.largura, height=a.altura, generator=g).images[0]
    rng = random.Random(a.semente)
    for i in range(a.n):
        desc, p = prompt(rng); seed = a.semente * 100000 + i
        g = torch.Generator('cuda').manual_seed(seed); t0 = time.time()
        im = gerar(p, g)
        iid = f'{a.semente:03d}_{i:05d}'
        im.save(out / f'{iid}.png')
        json.dump({'id': iid, 'descricao': desc, 'prompt': p, 'negativo': NEG, 'semente': seed, 'passos': a.passos,
                   'origem_sintetica': modelo, 'licenca_modelo': lic,
                   'segundos': round(time.time() - t0, 1)}, open(out / f'{iid}.json', 'w'), ensure_ascii=False)
        print(iid, desc, f'{time.time() - t0:.1f}s', flush=True)


if __name__ == '__main__':
    main()
