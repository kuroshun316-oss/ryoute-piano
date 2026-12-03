# 写真の楽譜を Audiveris が よみやすい 形に ととのえる
#  1) 紙の 四すみを さがして まっすぐに する（台形の ゆがみを なおす）
#  2) 五線の かたむきを なおす
#  3) かげ・明るさの ムラを けす
#  4) 五線の 間かくが 20px くらいに なるよう 大きさを そろえる
import sys, cv2, numpy as np

def order(pts):
    pts = pts.reshape(4, 2).astype(np.float32)
    s = pts.sum(1); d = np.diff(pts, axis=1).ravel()
    return np.array([pts[np.argmin(s)], pts[np.argmin(d)], pts[np.argmax(s)], pts[np.argmax(d)]], np.float32)

def find_page(gray):
    h, w = gray.shape
    k = 1000.0 / max(h, w)
    small = cv2.resize(gray, (int(w * k), int(h * k)))
    blur = cv2.GaussianBlur(small, (5, 5), 0)
    edges = cv2.Canny(blur, 40, 120)
    edges = cv2.dilate(edges, np.ones((3, 3), np.uint8))
    cnts, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    best = None
    for c in sorted(cnts, key=cv2.contourArea, reverse=True)[:8]:
        if cv2.contourArea(c) < 0.25 * small.shape[0] * small.shape[1]:
            break
        ap = cv2.approxPolyDP(c, 0.02 * cv2.arcLength(c, True), True)
        if len(ap) == 4 and cv2.isContourConvex(ap):
            best = ap / k
            break
    return best

def warp(img, quad):
    q = order(quad)
    wa = np.linalg.norm(q[1] - q[0]); wb = np.linalg.norm(q[2] - q[3])
    ha = np.linalg.norm(q[3] - q[0]); hb = np.linalg.norm(q[2] - q[1])
    W, H = int(max(wa, wb)), int(max(ha, hb))
    M = cv2.getPerspectiveTransform(q, np.float32([[0, 0], [W, 0], [W, H], [0, H]]))
    return cv2.warpPerspective(img, M, (W, H), flags=cv2.INTER_CUBIC, borderValue=255)

def flatten_light(gray):
    bg = cv2.morphologyEx(gray, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (25, 25)))
    bg = cv2.GaussianBlur(bg, (0, 0), 15)
    out = cv2.divide(gray, bg, scale=255)
    return cv2.normalize(out, None, 0, 255, cv2.NORM_MINMAX)

def staff_angle(gray):
    bw = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY_INV, 31, 15)
    w = gray.shape[1]
    lines = cv2.HoughLinesP(bw, 1, np.pi / 1800, threshold=200, minLineLength=w // 4, maxLineGap=10)
    if lines is None:
        return 0.0
    angs = [np.degrees(np.arctan2(y2 - y1, x2 - x1)) for x1, y1, x2, y2 in np.asarray(lines).reshape(-1, 4).astype(float)]
    angs = [a for a in angs if abs(a) < 10]
    return float(np.median(angs)) if angs else 0.0

def rotate(gray, ang):
    if abs(ang) < 0.05:
        return gray
    h, w = gray.shape
    M = cv2.getRotationMatrix2D((w / 2, h / 2), ang, 1.0)
    return cv2.warpAffine(gray, M, (w, h), flags=cv2.INTER_CUBIC, borderValue=255)

def interline(gray):
    # 五線の 間かく：黒い 横線の 行の あいだの 距離で いちばん 多いもの
    bw = (gray < 128).astype(np.uint8)
    rows = bw.sum(1)
    thr = 0.35 * gray.shape[1]
    ys = np.where(rows > thr)[0]
    if len(ys) < 10:
        return None
    groups = []; start = ys[0]; prev = ys[0]
    for y in ys[1:]:
        if y != prev + 1:
            groups.append((start + prev) / 2); start = y
        prev = y
    groups.append((start + prev) / 2)
    d = np.diff(groups)
    d = d[(d > 4) & (d < 80)]
    if len(d) < 4:
        return None
    hist = np.bincount(np.round(d).astype(int))
    return float(np.argmax(hist))

def main(src, dst):
    img = cv2.imread(src, cv2.IMREAD_GRAYSCALE)
    if img is None:
        sys.exit('read error')
    q = find_page(img)
    if q is not None:
        img = warp(img, q)
    img = flatten_light(img)
    img = rotate(img, staff_angle(img))
    il = interline(img)
    if il:
        k = max(0.5, min(3.0, 20.0 / il))
        if abs(k - 1) > 0.08:
            img = cv2.resize(img, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC if k > 1 else cv2.INTER_AREA)
    cv2.imwrite(dst, img)
    print('prep: page=%s interline=%s size=%s' % (q is not None, il, img.shape))

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
