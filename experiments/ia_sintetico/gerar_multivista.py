"""Sintético de IA (v8) com rótulo de direção pela construção: MV-Adapter T2MV-SDXL (Apache-2.0) gera o mesmo
personagem em câmeras ortográficas de azimute conhecido; cada vista vira pixel art (LoRA pixel-art-xl direto no
MV-Adapter e, opcionalmente, img2img com o mesmo LoRA).

Precisa do código do MV-Adapter em treino/terceiros/MV-Adapter (github.com/huanngzh/MV-Adapter @ 4277e001).
O pacote importa nvdiffrast (só usado na texturização 3D); aqui ele é substituído por um módulo vazio.

Uso (de treino/): python ../experiments/ia_sintetico/gerar_multivista.py --saida raw_ia/mv0 --n 8 [--repixelar 0.5]
"""
import argparse, json, random, sys, time, types
from pathlib import Path
import torch
from PIL import Image

AQUI = Path(__file__).resolve().parent
MV = AQUI.parents[1] / 'treino/terceiros/MV-Adapter'
sys.path.insert(0, str(MV)); sys.path.insert(0, str(AQUI))
sys.modules.setdefault('nvdiffrast', types.ModuleType('nvdiffrast')); sys.modules.setdefault('nvdiffrast.torch', types.ModuleType('nvdiffrast.torch'))
from gerar_turnaround import RACAS, SEXO, CLASSES, CORES  # noqa: E402

AZ = {0: 'frente', 90: 'esquerda', 180: 'costas', 270: 'direita'}   # conferido no piloto mv0: 90° vira para a esquerda da imagem
NEG = 'blurry, 3d render, photo, text, watermark, multiple characters, deformed, cropped, shadow, background'


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--saida', required=True); ap.add_argument('--n', type=int, default=8)
    ap.add_argument('--semente', type=int, default=0); ap.add_argument('--passos', type=int, default=40)
    ap.add_argument('--lado', type=int, default=768); ap.add_argument('--lora', type=float, default=1.0)
    ap.add_argument('--elevacao', type=float, default=30.0, help='elevação da câmera ortográfica em graus (30° = RPG top-down; 0° = frontal)')
    ap.add_argument('--repixelar', type=float, default=0.0, help='força do img2img pixel-art-xl depois (0 = não)')
    a = ap.parse_args()
    from diffusers import AutoencoderKL, StableDiffusionXLImg2ImgPipeline
    from mvadapter.pipelines.pipeline_mvadapter_t2mv_sdxl import MVAdapterT2MVSDXLPipeline
    from mvadapter.schedulers.scheduling_shift_snr import ShiftSNRScheduler
    from mvadapter.utils.geometry import get_plucker_embeds_from_cameras_ortho
    from mvadapter.utils.mesh_utils.camera import get_orthogonal_camera
    dev, dt = 'cuda', torch.float16
    pipe = MVAdapterT2MVSDXLPipeline.from_pretrained('stabilityai/stable-diffusion-xl-base-1.0',
                                                     vae=AutoencoderKL.from_pretrained('madebyollin/sdxl-vae-fp16-fix'))
    pipe.scheduler = ShiftSNRScheduler.from_scheduler(pipe.scheduler, shift_mode='interpolated', shift_scale=8.0)
    pipe.init_custom_adapter(num_views=4); pipe.load_custom_adapter('huanngzh/mv-adapter', weight_name='mvadapter_t2mv_sdxl.safetensors')
    pipe.to(device=dev, dtype=dt); pipe.cond_encoder.to(device=dev, dtype=dt)
    if a.lora > 0:
        pipe.load_lora_weights('nerijs/pixel-art-xl', adapter_name='pixel'); pipe.set_adapters(['pixel'], adapter_weights=[a.lora])
    if hasattr(pipe.vae, 'enable_slicing'): pipe.vae.enable_slicing()
    azs = list(AZ)
    cams = get_orthogonal_camera(elevation_deg=[a.elevacao] * 4, distance=[1.8] * 4, left=-0.55, right=0.55, bottom=-0.55, top=0.55,
                                 azimuth_deg=[x - 90 for x in azs], device=dev)
    ctrl = ((get_plucker_embeds_from_cameras_ortho(cams.c2w, [1.1] * 4, a.lado) + 1.0) / 2.0).clamp(0, 1)
    rep = None
    if a.repixelar > 0:
        rep = StableDiffusionXLImg2ImgPipeline.from_pretrained('stabilityai/stable-diffusion-xl-base-1.0', torch_dtype=dt, variant='fp16').to(dev)
        rep.load_lora_weights('nerijs/pixel-art-xl')
    out = Path(a.saida); out.mkdir(parents=True, exist_ok=True); rng = random.Random(a.semente)
    for i in range(a.n):
        r, s, c = rng.choice(RACAS), rng.choice(SEXO), rng.choice(CLASSES); c1, c2 = rng.sample(CORES, 2)
        desc = f'{r} {s}, {c}, {c1} and {c2} clothes'
        p = f'pixel art, full body {desc}, standing, detailed 16-bit rpg sprite, clean outline, plain white background'
        seed = a.semente * 100000 + i; t0 = time.time()
        ims = pipe(p, height=a.lado, width=a.lado, num_inference_steps=a.passos, guidance_scale=7.0, num_images_per_prompt=4,
                   control_image=ctrl, control_conditioning_scale=1.0, negative_prompt=NEG, max_sequence_length=214,
                   generator=torch.Generator(dev).manual_seed(seed)).images
        iid = f'{a.semente:03d}_{i:05d}'; vistas = {}
        for az, im in zip(azs, ims):
            if rep is not None:
                im = rep(p, image=im, strength=a.repixelar, negative_prompt=NEG, num_inference_steps=30, guidance_scale=6.0,
                         generator=torch.Generator(dev).manual_seed(seed)).images[0]
            nome = f'{iid}_az{az:03d}.png'; im.save(out / nome); vistas[AZ[az]] = nome
        json.dump({'id': iid, 'descricao': desc, 'prompt': p, 'negativo': NEG, 'semente': seed, 'elevacao_deg': a.elevacao, 'vistas': vistas,
                   'origem_sintetica': 'ia:sdxl-base-1.0+mv-adapter-t2mv+pixel-art-xl' + ('+img2img' if rep else ''),
                   'licenca_modelo': 'CreativeML OpenRAIL++-M; MV-Adapter Apache-2.0; pixel-art-xl OpenRAIL-M',
                   'segundos': round(time.time() - t0, 1)}, open(out / f'{iid}.json', 'w'), ensure_ascii=False)
        print(iid, desc, f'{time.time() - t0:.1f}s', flush=True)


if __name__ == '__main__':
    main()
