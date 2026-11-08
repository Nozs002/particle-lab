"""Run reproducible synthetic smoke experiments (not a final evaluation)."""
import csv
import json
import platform
import time
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import scipy
from PIL import Image
from src.otsu import otsu
from src.local_threshold import sauvola
from src.particle_analysis import particles
from src.evaluation import evaluate


def write_csv(path, rows):
    if rows:
        with path.open('w', newline='', encoding='utf-8') as stream:
            writer = csv.DictWriter(stream, fieldnames=rows[0])
            writer.writeheader()
            writer.writerows(rows)


def synthetic(seed, uneven=False):
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[:256, :256]
    truth = np.zeros((256, 256), dtype=np.uint16)
    index = 0
    for cy in (40, 98, 156, 214):
        for cx in (40, 98, 156, 214):
            index += 1
            radius = rng.integers(8, 15)
            disk = (x-cx)**2 + (y-cy)**2 <= radius**2
            truth[disk] = index
    background = 35 + (125*x/255 if uneven else 0)
    image = background + (truth > 0)*65 + rng.normal(0, 8, truth.shape)
    return np.clip(np.rint(image), 0, 255).astype(np.uint8), truth


def main():
    output = Path('results/synthetic')
    output.mkdir(parents=True, exist_ok=True)
    metrics, timings = [], []
    methods = {'otsu': otsu, 'sauvola_r15_k02': sauvola}
    for uneven in (False, True):
        for seed in (11, 22, 33):
            name = f'{"gradient" if uneven else "uniform"}_{seed}'
            folder = output / name
            folder.mkdir(exist_ok=True)
            image, truth = synthetic(seed, uneven)
            Image.fromarray(image).save(folder / 'input.tif')
            Image.fromarray(truth).save(folder / 'truth_instances.tif')
            fig, axes = plt.subplots(1, 4, figsize=(12, 3))
            axes[0].imshow(image, cmap='gray', vmin=0, vmax=255)
            axes[0].set_title('Input')
            axes[1].imshow(truth, cmap='nipy_spectral')
            axes[1].set_title('Ground truth')
            for ax, (method, function) in zip(axes[2:], methods.items()):
                function(image)  # warm-up
                for repeat in range(5):
                    start = time.perf_counter_ns()
                    mask, threshold = function(image)
                    elapsed = (time.perf_counter_ns()-start)/1e6
                    timings.append(dict(image=name, method=method, repeat=repeat,
                                        threshold_time_ms=elapsed))
                labels, objects = particles(mask, min_area=20)
                scores = evaluate(labels, truth)
                metrics.append(dict(image=name, method=method, **scores))
                write_csv(folder / f'{method}_particles.csv', objects)
                Image.fromarray((mask*255).astype(np.uint8)).save(folder / f'{method}_raw_mask.tif')
                Image.fromarray(labels.astype(np.uint16)).save(folder / f'{method}_labels.tif')
                ax.imshow(labels, cmap='nipy_spectral')
                ax.set_title(f'{method}\nDice={scores["dice"]:.3f}, N={len(objects)}')
            for ax in axes:
                ax.axis('off')
            fig.tight_layout()
            fig.savefig(folder / 'comparison.png', dpi=140)
            plt.close(fig)
    write_csv(output / 'metrics.csv', metrics)
    write_csv(output / 'timings.csv', timings)
    metadata = dict(python=platform.python_version(), platform=platform.platform(),
                    numpy=np.__version__, scipy=scipy.__version__, seeds=[11, 22, 33],
                    repeats=5, min_area=20, connectivity=8, matching_iou=0.5,
                    note='Synthetic development data only; no Fiji validation or DiLiM results yet.')
    (output / 'environment.json').write_text(json.dumps(metadata, indent=2), encoding='utf-8')
    for row in metrics:
        print(f'{row["image"]:12} {row["method"]:18} Dice={row["dice"]:.3f} '
              f'count={row["predicted_count"]}/{row["true_count"]}')


if __name__ == '__main__':
    main()
