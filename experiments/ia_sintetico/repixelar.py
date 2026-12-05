"""Segunda passada: folha do FLUX (vistas consistentes, mas sem grade de pixel) -> img2img no SDXL + pixel-art-xl,
que redesenha em pixel art com grade de 8 px mantendo pose, roupa e ordem das vistas.

Uso (de treino/): python ../experiments/ia_sintetico/repixelar.py raw_ia/piloto2_flux raw_ia/piloto2_fx [--forca 0.55] [--n 200]
"""
import argparse, json, time
from pathlib import Path
import torch
from PIL import Image

BASE = 'stabilityai/stable-diffusion-xl-base-1.0'
LORA = 'nerijs/pixel-art-xl'
NEG = 'blurry, 3d render, photo, text, watermark, signature, frame, border, cropped, deformed, anti-aliasing'


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('entrada'); ap.add_argument('saida')
    ap.add_argument('--forca', type=float, default=0.55); ap.add_argument('--n', type=int, default=10 ** 9)
    ap.add_argument('--passos', type=int, default=30)
    a = ap.parse_args()
    from diffusers import StableDiffusionXLImg2ImgPipeline
    pipe = StableDiffusionXLImg2ImgPipeline.from_pretrained(BASE, torch_dtype=torch.float16, variant='fp16', use_safetensors=True).to('cuda')
    pipe.load_lora_weights(LORA)
    out = Path(a.saida); out.mkdir(parents=True, exist_ok=True)
    for png in sorted(Path(a.entrada).glob('*.png'))[:a.n]:
        meta = json.load(open(png.with_suffix('.json'))); t0 = time.time()
        g = torch.Generator('cuda').manual_seed(meta['semente'])
        im = pipe(meta['prompt'], image=Image.open(png).convert('RGB'), strength=a.forca, negative_prompt=NEG,
                  num_inference_steps=a.passos, guidance_scale=6.0, generator=g).images[0]
        im.save(out / png.name)
        meta |= {'origem_sintetica': meta['origem_sintetica'] + '>sdxl-img2img+pixel-art-xl', 'forca_img2img': a.forca,
                 'licenca_modelo': meta['licenca_modelo'] + '; CreativeML OpenRAIL++-M + OpenRAIL-M'}
        json.dump(meta, open(out / png.with_suffix('.json').name, 'w'), ensure_ascii=False)
        print(png.stem, f'{time.time() - t0:.1f}s', flush=True)


if __name__ == '__main__':
    main()
