"""有號距離場（SDF）＋平滑聯集（D109 第九版，2026-12-10；主 session：凸包做法退件，改 SDF smooth-min）。

軀幹（橢球）、脖子、胸、上臂與前臂（錐形膠囊 round cone）寫成距離函式，用 polynomial smooth-min 聯集：
腋下、肩膀自動形成圓潤的倒角，沒有平面、沒有平台。網格化用 surface nets（和 marching cubes 一樣從格點抽等值面；
環境裡沒有 marching cubes 的套件、也不准安裝，surface nets 不需要大張查表），抽完後把頂點沿梯度投影回零面；
法線直接用 SDF 的梯度（解析法線）。全部用 numpy 向量化。
"""
import numpy as np


def ellipsoid(c, r):
    """橢球（中心 c、三軸半徑 r）的近似距離（Inigo Quilez 的 k0·(k0−1)/k1）"""
    c, r = np.asarray(c, float), np.asarray(r, float)

    def f(P):
        q = P - c
        k0 = np.linalg.norm(q / r, axis=1)
        k1 = np.linalg.norm(q / (r * r), axis=1)
        return k0 * (k0 - 1.0) / np.maximum(k1, 1e-9)
    return f


def sphere(c, r):
    c = np.asarray(c, float)
    return lambda P: np.linalg.norm(P - c, axis=1) - r


def round_cone(a, b, r1, r2):
    """錐形膠囊：a（半徑 r1）到 b（半徑 r2），兩端是球（Inigo Quilez 的 sdRoundCone）"""
    a, b = np.asarray(a, float), np.asarray(b, float)
    ba = b - a
    l2 = float(ba @ ba)
    rr = r1 - r2
    a2 = l2 - rr * rr
    il2 = 1.0 / l2

    def f(P):
        pa = P - a
        y = pa @ ba
        z = y - l2
        x2 = np.sum((pa * l2 - np.outer(y, ba)) ** 2, axis=1)
        y2 = y * y * l2
        z2 = z * z * l2
        k = np.sign(rr) * rr * rr * x2
        d_mid = (np.sqrt(np.maximum(x2 * a2 * il2, 0.0)) + y * rr) * il2 - r1
        d_b = np.sqrt(x2 + z2) * il2 - r2
        d_a = np.sqrt(x2 + y2) * il2 - r1
        return np.where(np.sign(z) * a2 * z2 > k, d_b, np.where(np.sign(y) * a2 * y2 < k, d_a, d_mid))
    return f


def smin(fa, fb, k):
    """polynomial smooth-min：混合半徑 k（公尺）"""
    def f(P):
        a, b = fa(P), fb(P)
        h = np.maximum(k - np.abs(a - b), 0.0) / k
        return np.minimum(a, b) - h * h * k * 0.25
    return f


def grad(f, P, eps=1e-4):
    g = np.zeros_like(P)
    for i in range(3):
        d = np.zeros(3)
        d[i] = eps
        g[:, i] = (f(P + d) - f(P - d)) / (2 * eps)
    return g


def project(f, P, iters=4):
    """頂點沿梯度投影回零面（牛頓法）"""
    P = P.copy()
    for _ in range(iters):
        d = f(P)
        g = grad(f, P)
        P -= (d / np.maximum(np.sum(g * g, axis=1), 1e-12))[:, None] * g
    return P


def normals(f, P):
    g = grad(f, P)
    return g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-12)


def surface_nets(f, lo, hi, h):
    """在 [lo, hi] 的格點（間距 h，x 方向對 0 對稱）取 f，抽出 f = 0 的等值面：每個跨過零的格子放一個頂點（格子各邊交點的平均），
    每條跨過零的格線連成一個四邊形。回傳 (頂點, 四邊形)"""
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    nxh = int(np.ceil(max(abs(lo[0]), abs(hi[0])) / h)) + 1
    xs = np.arange(-nxh, nxh + 1) * h
    ys = np.arange(lo[1], hi[1] + h, h)
    zs = np.arange(lo[2], hi[2] + h, h)
    G = np.stack(np.meshgrid(xs, ys, zs, indexing='ij'), -1).reshape(-1, 3)
    F = np.empty(len(G))
    for i in range(0, len(G), 2_000_000):
        F[i:i + 2_000_000] = f(G[i:i + 2_000_000])
    nx, ny, nz = len(xs), len(ys), len(zs)
    F = F.reshape(nx, ny, nz)
    S = F < 0
    code = np.zeros((nx - 1, ny - 1, nz - 1), np.uint8)
    corners = [(0, 0, 0), (1, 0, 0), (0, 1, 0), (1, 1, 0), (0, 0, 1), (1, 0, 1), (0, 1, 1), (1, 1, 1)]
    for bit, (i, j, k) in enumerate(corners):
        code |= S[i:nx - 1 + i, j:ny - 1 + j, k:nz - 1 + k].astype(np.uint8) << bit
    active = (code != 0) & (code != 255)
    idx = np.argwhere(active)
    edges = [((0, 0, 0), (1, 0, 0)), ((0, 1, 0), (1, 1, 0)), ((0, 0, 1), (1, 0, 1)), ((0, 1, 1), (1, 1, 1)),
             ((0, 0, 0), (0, 1, 0)), ((1, 0, 0), (1, 1, 0)), ((0, 0, 1), (0, 1, 1)), ((1, 0, 1), (1, 1, 1)),
             ((0, 0, 0), (0, 0, 1)), ((1, 0, 0), (1, 0, 1)), ((0, 1, 0), (0, 1, 1)), ((1, 1, 0), (1, 1, 1))]
    acc = np.zeros((len(idx), 3))
    cnt = np.zeros(len(idx))
    for a, b in edges:
        a, b = np.array(a), np.array(b)
        fa = F[idx[:, 0] + a[0], idx[:, 1] + a[1], idx[:, 2] + a[2]]
        fb = F[idx[:, 0] + b[0], idx[:, 1] + b[1], idx[:, 2] + b[2]]
        m = (fa < 0) != (fb < 0)
        t = np.where(m, fa / np.where(m, fa - fb, 1.0), 0.0)
        pos = idx + a + t[:, None] * (b - a)
        acc[m] += pos[m]
        cnt[m] += 1
    V = acc / cnt[:, None]
    V = np.stack([xs[0] + V[:, 0] * h, ys[0] + V[:, 1] * h, zs[0] + V[:, 2] * h], 1)
    vid = -np.ones(code.shape, np.int64)
    vid[active] = np.arange(len(idx))
    quads = []
    # x 方向的格線 (i,j,k)–(i+1,j,k)：四個共用它的格子 (i, j-1/j, k-1/k)
    for axis in range(3):
        o = [0, 0, 0]
        o[axis] = 1
        A = S[:nx - o[0], :ny - o[1], :nz - o[2]]
        B = S[o[0]:, o[1]:, o[2]:]
        ch = A != B
        e = np.argwhere(ch)
        u, v = [ax for ax in range(3) if ax != axis]
        ok = (e[:, u] >= 1) & (e[:, v] >= 1) & (e[:, u] < code.shape[u]) & (e[:, v] < code.shape[v]) & (e[:, axis] < code.shape[axis])
        e = e[ok]
        inside_low = A[e[:, 0], e[:, 1], e[:, 2]]

        def cell(du, dv):
            c = e.copy()
            c[:, u] -= du
            c[:, v] -= dv
            return vid[c[:, 0], c[:, 1], c[:, 2]]
        q = np.stack([cell(1, 1), cell(0, 1), cell(0, 0), cell(1, 0)], 1)
        # (u, v) 不是 axis 之後的輪替順序時（y 軸：u=x、v=z）繞向要反過來
        flip = inside_low if axis != 1 else ~inside_low
        q = np.where(flip[:, None], q[:, ::-1], q)
        quads.append(q)
    Q = np.concatenate(quads)[:, ::-1]  # 法線朝外
    Q = Q[(Q >= 0).all(1)]
    return V, Q
