"""一整塊的身體（docs/39 第 0 節、docs/29 4e）：手臂、腿、脖子從身體「自然長出來」，像同一塊黏土捏的。

做法（不用拼零件，也不靠體素重建後再補）：
  1. 用基本形（橢球、粗細漸變的膠囊）寫一個「有號距離場」，用**平滑聯集**（smooth min）合起來——
     肩膀、腋下、胯下、脖子的接合處自動變成圓角（k = 圓角的大小），不會有「球插在身體上」的折線。
  2. 表面網格（surface nets，一格 h 公尺）：每個跨過表面的格子一個頂點，再沿距離場的梯度投影到表面上。
  3. 骨頭權重：每個頂點先歸給「最近的基本形」的骨頭，再沿網格擴散 N 次——關節處自然有一圈平滑的過渡權重（關節帶），
     而且只沿著表面擴散，不會讓手臂的權重跳到身體側面。
  4. 交給 Blender 減面（左右對稱）到預算；之後依位置上色（build.py）。
純 numpy，沒有外部套件。
"""
import math
import numpy as np


def smin(a, b, k):
    """多項式平滑最小值（k = 圓角的寬度，公尺）"""
    if k <= 0:
        return np.minimum(a, b)
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return b * (1 - h) + a * h - k * h * (1 - h)


class Body:
    def __init__(self):
        self.prims = []  # (函式, 骨頭, 標籤, 圓角 k)

    def ellipsoid(self, c, r, bone, tag, k=0.03):
        c = np.array(c, float)
        r = np.array(r, float)

        def f(p):
            q = (p - c) / r
            k0 = np.linalg.norm(q, axis=-1)
            k1 = np.linalg.norm((p - c) / (r * r), axis=-1)
            return k0 * (k0 - 1.0) / np.maximum(k1, 1e-9)
        self.prims.append((f, bone, tag, k))
        return self

    def capsule(self, a, b, ra, rb, bone, tag, k=0.03):
        a = np.array(a, float)
        b = np.array(b, float)
        ab = b - a
        L2 = float(ab @ ab)

        def f(p):
            t = np.clip(((p - a) @ ab) / L2, 0.0, 1.0)
            q = a + t[..., None] * ab
            return np.linalg.norm(p - q, axis=-1) - (ra + (rb - ra) * t)
        self.prims.append((f, bone, tag, k))
        return self

    def revolve(self, prof, bone, tag, k=0.03):
        """繞 Z 軸的旋轉體（prof：[(半徑, 高度)…] 由下往上，半徑依高度線性內插；上下是平的）。距離是近似值（零值面正確），夠表面網格用"""
        zs = np.array([z for _, z in prof])
        rs = np.array([r for r, _ in prof])

        def f(p):
            z = p[..., 2]
            rho = np.hypot(p[..., 0], p[..., 1])
            r = np.interp(z, zs, rs)
            return np.maximum(np.maximum(rho - r, zs[0] - z), z - zs[-1])
        self.prims.append((f, bone, tag, k))
        return self

    def field(self, p):
        """p：(..., 3) → (距離, 最近的基本形編號)"""
        d = None
        raw = []
        for f, _, _, k in self.prims:
            di = f(p)
            raw.append(di)
            d = di if d is None else smin(d, di, k)
        return d, np.argmin(np.stack(raw, 0), 0)

    def grad(self, p, e=1e-4):
        g = np.zeros_like(p)
        for i in range(3):
            dp = np.zeros(3)
            dp[i] = e
            g[..., i] = (self.field(p + dp)[0] - self.field(p - dp)[0]) / (2 * e)
        return g

    def polygonize(self, lo, hi, h):
        """表面網格；回傳 (頂點 (n,3), 四邊形 (m,4), 每個頂點最近的基本形編號)。格子以 x = 0 對稱（左右對稱的網格）"""
        lo = np.array(lo, float)
        hi = np.array(hi, float)
        nxh = int(math.ceil(max(abs(lo[0]), abs(hi[0])) / h)) + 1
        xs = (np.arange(-nxh, nxh + 1)) * h
        ys = np.arange(lo[1], hi[1] + h, h)
        zs = np.arange(lo[2], hi[2] + h, h)
        X, Y, Z = np.meshgrid(xs, ys, zs, indexing='ij')
        P = np.stack([X, Y, Z], -1)
        D, _ = self.field(P)
        nx, ny, nz = D.shape
        inside = D < 0
        # 格子（cell）：8 個角有正有負 → 一個頂點（先放格子中心，之後投影到表面）
        c = np.zeros((nx - 1, ny - 1, nz - 1), bool)
        mn = np.full(c.shape, np.inf)
        mx = np.full(c.shape, -np.inf)
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    s = D[dx:nx - 1 + dx, dy:ny - 1 + dy, dz:nz - 1 + dz]
                    mn = np.minimum(mn, s)
                    mx = np.maximum(mx, s)
        c = (mn < 0) & (mx >= 0)
        idx = -np.ones(c.shape, np.int64)
        cid = np.argwhere(c)
        idx[c] = np.arange(len(cid))
        V = (P[cid[:, 0], cid[:, 1], cid[:, 2]] + h / 2)
        quads = []
        # x 方向的邊 (i,j,k)-(i+1,j,k)：四周 4 個格子 (i, j-1..j, k-1..k)
        e = inside[:-1, 1:-1, 1:-1] != inside[1:, 1:-1, 1:-1]
        for i, j, k in np.argwhere(e):
            j += 1
            k += 1
            q = [idx[i, j - 1, k - 1], idx[i, j, k - 1], idx[i, j, k], idx[i, j - 1, k]]
            quads.append(q if inside[i, j, k] else q[::-1])
        e = inside[1:-1, :-1, 1:-1] != inside[1:-1, 1:, 1:-1]
        for i, j, k in np.argwhere(e):
            i += 1
            k += 1
            q = [idx[i - 1, j, k - 1], idx[i - 1, j, k], idx[i, j, k], idx[i, j, k - 1]]
            quads.append(q if inside[i, j, k] else q[::-1])
        e = inside[1:-1, 1:-1, :-1] != inside[1:-1, 1:-1, 1:]
        for i, j, k in np.argwhere(e):
            i += 1
            j += 1
            q = [idx[i - 1, j - 1, k], idx[i, j - 1, k], idx[i, j, k], idx[i - 1, j, k]]
            quads.append(q if inside[i, j, k] else q[::-1])
        Q = np.array(quads, np.int64)
        # 投影到表面（牛頓法幾步）
        for _ in range(4):
            d, _ = self.field(V)
            g = self.grad(V)
            V = V - (d / np.maximum((g * g).sum(-1), 1e-9))[:, None] * g
        _, lab = self.field(V)
        return V, Q, lab

    def weights(self, V, Q, lab, bones, iters=30):
        """每個頂點歸給最近基本形的骨頭，沿網格擴散 iters 次 → (n, 骨頭數) 的權重（每列總和 1）"""
        bi = {b: i for i, b in enumerate(bones)}
        W = np.zeros((len(V), len(bones)))
        W[np.arange(len(V)), [bi[self.prims[l][1]] for l in lab]] = 1.0
        E = np.concatenate([Q[:, [0, 1]], Q[:, [1, 2]], Q[:, [2, 3]], Q[:, [3, 0]]])
        E = np.unique(np.sort(E, 1), axis=0)
        deg = np.bincount(E.ravel(), minlength=len(V)).astype(float)
        for _ in range(iters):
            acc = W.copy()
            np.add.at(acc, E[:, 0], W[E[:, 1]])
            np.add.at(acc, E[:, 1], W[E[:, 0]])
            W = acc / (1 + deg)[:, None]
        return W
