import cv2
import numpy as np
import matplotlib.pyplot as plt
import os
from collections import deque


def load_image(path):
    img = cv2.imread(path)
    if img is None:
        raise FileNotFoundError(f"Imagem não encontrada: {path}")
    return img


def resize_nearest(img, size=250):
    h, w = img.shape[:2]
    scale = size / max(h, w)
    nh, nw = int(h * scale), int(w * scale)
    ri = (np.arange(nh) / scale).astype(int).clip(0, h - 1)
    ci = (np.arange(nw) / scale).astype(int).clip(0, w - 1)
    return img[np.ix_(ri, ci)]


def to_grayscale(img):
    return 0.114 * img[:, :, 0] + 0.587 * img[:, :, 1] + 0.299 * img[:, :, 2]


def _patch_view(arr, k, pad_val=0):
    # janelas deslizantes via stride_tricks, sem copiar dados
    mode = pad_val if isinstance(pad_val, str) else 'constant'
    kw = {} if isinstance(pad_val, str) else {'constant_values': pad_val}
    padded = np.pad(arr, k, mode=mode, **kw)
    h, w = arr.shape
    size = 2 * k + 1
    return np.lib.stride_tricks.as_strided(
        padded, shape=(h, w, size, size), strides=padded.strides * 2
    )


def gaussian_blur(gray, size=5, sigma=1.0):
    k = size // 2
    x, y = np.mgrid[-k:k + 1, -k:k + 1]
    kernel = np.exp(-(x ** 2 + y ** 2) / (2 * sigma ** 2))
    kernel /= kernel.sum()
    return (_patch_view(gray, k, 'edge') * kernel).sum(axis=(2, 3))


def binarize(gray, thresh=140):
    return (gray < thresh).astype(np.uint8)


def dilate(binary, size=7):
    return (_patch_view(binary.astype(np.uint8), size // 2).max(axis=(2, 3)) > 0).astype(np.uint8)


def erode(binary, size=7):
    # pad 1 pra não cortar as bordas
    return (_patch_view(binary.astype(np.uint8), size // 2, pad_val=1).min(axis=(2, 3)) > 0).astype(np.uint8)


def morphological_close(binary, size=3):
    return erode(dilate(binary, size), size)


def largest_component(binary):
    h, w = binary.shape
    labeled = np.zeros_like(binary, dtype=int)
    label = 0
    sizes = {}
    for i in range(h):
        for j in range(w):
            if binary[i, j] == 1 and labeled[i, j] == 0:
                label += 1
                count = 0
                queue = deque([(i, j)])
                labeled[i, j] = label
                while queue:
                    r, c = queue.popleft()
                    count += 1
                    for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                        nr, nc = r + dr, c + dc
                        if 0 <= nr < h and 0 <= nc < w and binary[nr, nc] == 1 and labeled[nr, nc] == 0:
                            labeled[nr, nc] = label
                            queue.append((nr, nc))
                sizes[label] = count
    if not sizes:
        return binary
    return (labeled == max(sizes, key=sizes.get)).astype(np.uint8)


def fill_holes(binary):
    # BFS pelo fundo partindo das bordas; o que não for alcançado é buraco interno
    h, w = binary.shape
    visited = np.zeros_like(binary, dtype=bool)
    queue = deque()
    for i in range(h):
        for j in [0, w - 1]:
            if binary[i, j] == 0 and not visited[i, j]:
                visited[i, j] = True
                queue.append((i, j))
    for j in range(w):
        for i in [0, h - 1]:
            if binary[i, j] == 0 and not visited[i, j]:
                visited[i, j] = True
                queue.append((i, j))
    while queue:
        r, c = queue.popleft()
        for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            nr, nc = r + dr, c + dc
            if 0 <= nr < h and 0 <= nc < w and binary[nr, nc] == 0 and not visited[nr, nc]:
                visited[nr, nc] = True
                queue.append((nr, nc))
    filled = binary.copy()
    filled[(binary == 0) & ~visited] = 1
    return filled


def find_border(binary):
    padded = np.pad(binary, 1, constant_values=0)
    interior = (padded[:-2, 1:-1] & padded[2:, 1:-1] &
                padded[1:-1, :-2] & padded[1:-1, 2:]).astype(np.uint8)
    return binary & ~interior


def nearest_neighbor_sort(pts):
    n = len(pts)
    if n == 0:
        return pts
    visited = np.zeros(n, dtype=bool)
    order = [0]
    visited[0] = True
    for _ in range(n - 1):
        last = pts[order[-1]]
        dists = np.linalg.norm(pts - last, axis=1)
        dists[visited] = np.inf
        order.append(int(np.argmin(dists)))
        visited[order[-1]] = True
    return pts[order]


def map_to_turtlesim(pts, margin=1.0, canvas=10.5):
    # Y invertido: imagem cresce pra baixo, turtlesim cresce pra cima
    x_min, y_min = pts.min(axis=0)
    x_max, y_max = pts.max(axis=0)
    scale = (canvas - 2 * margin) / max(x_max - x_min, y_max - y_min)
    tx = margin + (pts[:, 0] - x_min) * scale
    ty = canvas - margin - (pts[:, 1] - y_min) * scale
    return np.stack([tx, ty], axis=1)


def process_image(img_path, output_dir=None, step=1):
    img = load_image(img_path)
    img_small = resize_nearest(img, 250)
    gray = to_grayscale(img_small)
    blurred = gaussian_blur(gray)

    binary = binarize(blurred, thresh=140)
    dog = largest_component(binary)
    closed = morphological_close(dog, size=3)
    solid = fill_holes(closed)
    border = find_border(solid)

    ys, xs = np.where(border > 0)
    pts = np.stack([xs, ys], axis=1)[::step]
    pts_sorted = nearest_neighbor_sort(pts)
    ts_pts = map_to_turtlesim(pts_sorted)

    if output_dir:
        os.makedirs(output_dir, exist_ok=True)
        fig, axes = plt.subplots(1, 4, figsize=(16, 4))
        axes[0].imshow(cv2.cvtColor(img_small, cv2.COLOR_BGR2RGB))
        axes[0].set_title('Original')
        axes[1].imshow(binary, cmap='gray')
        axes[1].set_title('Binarizacao')
        axes[2].imshow(solid, cmap='gray')
        axes[2].set_title('Solido preenchido')
        axes[3].imshow(border, cmap='gray')
        axes[3].set_title('Contorno final')
        for ax in axes:
            ax.axis('off')
        plt.tight_layout()
        plt.savefig(os.path.join(output_dir, 'pipeline.png'), dpi=100)
        plt.close()
        print(f'pipeline salva em {output_dir}/pipeline.png')

    return ts_pts
