"""Layered 2.5D rig built from one soldier PNG.

The photo-style sprite is cut into: legs, upper-body plate (clean, rifle removed),
head (optionally mirrored so it faces the firing direction), left forearm skin,
and a rigid "gun" group (rifle + magazine + both gloves). Poses are made by
affine transforms of those layers; nothing is redrawn or regenerated, so the
face, uniform and flag patch stay pixel-identical to the upload.
"""
import numpy as np, cv2
from PIL import Image

SRC = 'work/soldier_src.png'
WS = 0.64                     # working scale (exactly 2x supersample of the final 0.32)
PIVOT_GUN = (445.0, 325.0)    # rifle butt at shoulder (orig coords)
HIP = (560.0, 600.0)          # upper-body lean pivot
NECK = (592.0, 235.0)         # head tilt pivot
CUT_Y = 600                   # legs / upper-body split line

RIFLE = [(462,296),(503,325),(530,352),(553,372),(572,377),(603,380),(620,395),(652,433),(688,462),(716,487),(748,512),(780,552),(795,572),(808,590),(812,608),(838,610),(852,615),(850,628),(846,634),(838,664),(822,668),(806,654),(796,643),
         (778,622),(745,595),(715,575),(690,556),(655,530),(632,505),(612,488),(595,468),(575,440),(562,412),(547,402),(507,389),(450,364),(423,350)]
MAG   = [(597,468),(615,478),(632,492),(637,520),(635,560),(631,600),(585,600),(580,562),(577,527),(585,495)]
LGLOVE= [(487,413),(513,413),(540,419),(570,427),(587,440),(603,446),(608,462),(597,468),(573,474),(557,486),(540,492),(520,488),(500,471),(480,466),(474,447),(477,427)]
LSKIN = [(427,417),(487,419),(487,467),(440,474),(407,481),(398,477),(400,458),(412,424)]
RHAND = [(672,528),(690,518),(715,518),(738,523),(745,548),(740,576),(731,591),(715,589),(700,591),(682,582),(672,556)]
RSKIN = [(724,493),(760,491),(773,505),(769,526),(756,537),(741,530),(734,516),(721,500)]
HEAD  = [(430,0),(710,0),(710,178),(655,178),(632,184),(618,180),(600,190),(588,200),(572,208),(548,215),(520,215),(503,209),(430,209)]
HULL  = [(405,296),(560,290),(712,380),(716,470),(714,538),(706,560),(703,592),(712,612),(640,620),(560,620),(420,606),(398,560),(398,400),(405,330)]


def _poly(shape, pts, blur=0.0, grow=0):
    m = np.zeros(shape, np.uint8)
    cv2.fillPoly(m, [np.array(pts, np.int32)], 255)
    if grow > 0:
        m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*grow+1, 2*grow+1)))
    m = m.astype(np.float32) / 255.0
    if blur > 0:
        m = cv2.GaussianBlur(m, (0, 0), blur)
    return m


def _premul(rgb, a):
    return np.dstack([rgb.astype(np.float32) * a[..., None], a])


def _to_ws(layer):
    h, w = layer.shape[:2]
    return cv2.resize(layer, (int(round(w*WS)), int(round(h*WS))), interpolation=cv2.INTER_AREA)


class Rig:
    def __init__(self, mirror_head=True, mirror_axis=592.0):
        im = np.array(Image.open(SRC).convert('RGBA'))
        self.H, self.W = im.shape[:2]
        rgb = im[..., :3]; a0 = im[..., 3].astype(np.float32) / 255.0
        sh = a0.shape
        # --- masks (orig res) ---
        m_gun = np.clip(_poly(sh, RIFLE) + _poly(sh, MAG) + _poly(sh, LGLOVE) + _poly(sh, RHAND), 0, 1)
        m_gun_soft = cv2.GaussianBlur(m_gun, (0, 0), 1.2)
        m_lskin = _poly(sh, LSKIN)
        m_rskin = _poly(sh, RSKIN)
        m_head = _poly(sh, HEAD)
        # skin left-end feather so it blends into the static cuff
        xs = np.arange(self.W, dtype=np.float32)[None, :]
        lskin_ramp = np.clip((xs - 398.0) / 30.0, 0, 1)
        m_lskin_soft = cv2.GaussianBlur(m_lskin, (0, 0), 1.2) * lskin_ramp
        m_rskin_soft = cv2.GaussianBlur(m_rskin, (0, 0), 1.2)
        m_head_soft = cv2.GaussianBlur(m_head, (0, 0), 1.0)

        # --- clean plate: remove gun, skins, head; inpaint what was hidden ---
        removed = np.clip(m_gun + m_lskin + m_rskin, 0, 1)
        removed_d = cv2.dilate((removed > 0.01).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (25, 25)))
        hull = np.clip(_poly(sh, HULL) + _poly(sh, RSKIN, grow=4), 0, 1) > 0.5
        fill_all = (removed_d > 0)            # everything we cut out is treated as unknown by the inpainter
        unk = fill_all & hull                 # ...but only the part inside the torso hull becomes opaque
        unk_u8 = fill_all.astype(np.uint8) * 255
        bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
        bgr_in = bgr.copy()
        bgr_in[fill_all] = 0
        inp = cv2.inpaint(bgr_in, unk_u8, 6, cv2.INPAINT_TELEA)
        inp_rgb = cv2.cvtColor(inp, cv2.COLOR_BGR2RGB)
        # restore camo-like grain over the inpainted area
        rng = np.random.default_rng(7)
        grain = cv2.GaussianBlur(rng.normal(0, 1, sh).astype(np.float32), (0, 0), 1.3) * 16.0
        inp_rgb = np.clip(inp_rgb.astype(np.float32) + grain[..., None] * fill_all[..., None], 0, 255)
        # clone vest-pouch texture behind the magazine / support hand (blur-free fill)
        known = (~fill_all) & (a0 > 0.5)
        DX = 118
        shifted = np.zeros_like(inp_rgb); shifted[:, DX:] = rgb[:, :-DX]
        shifted_ok = np.zeros(sh, bool); shifted_ok[:, DX:] = known[:, :-DX]
        xs_full = np.arange(self.W)[None, :]
        zone = unk & (xs_full >= 560) & shifted_ok & (np.arange(self.H)[:, None] >= 455)
        dist = cv2.distanceTransform(fill_all.astype(np.uint8), cv2.DIST_L2, 3)
        wclone = np.clip(dist / 14.0, 0, 1) * zone
        wclone = cv2.GaussianBlur(wclone.astype(np.float32), (0, 0), 2.0)
        inp_rgb = inp_rgb * (1 - wclone[..., None]) + shifted.astype(np.float32) * wclone[..., None]
        plate_rgb = np.where(unk[..., None], inp_rgb, rgb.astype(np.float32))
        plate_a = np.where(unk, 1.0, a0 * (1.0 - (removed > 0.5)))
        # head region: clear, but keep a scarf strip under the beard line
        head_bin = m_head > 0.5
        ys = np.arange(self.H)[:, None]
        bottoms = np.where(head_bin.any(0), self.H - 1 - np.argmax(head_bin[::-1], axis=0), -1)[None, :]
        strip = head_bin & (ys > bottoms - 11) & (a0 > 0.5)
        hu = head_bin.astype(np.uint8) * 255
        bgr2 = cv2.cvtColor(plate_rgb.astype(np.uint8), cv2.COLOR_RGB2BGR)
        bgr2[head_bin] = 0
        hin = cv2.inpaint(bgr2, hu, 5, cv2.INPAINT_TELEA)
        hin_rgb = cv2.cvtColor(hin, cv2.COLOR_BGR2RGB).astype(np.float32)
        plate_rgb = np.where(strip[..., None], hin_rgb, plate_rgb)
        plate_a = np.where(head_bin, np.where(strip, 1.0, 0.0), plate_a)
        # kill leftover rifle fringe (thin rod / muzzle) outside the torso, below the cuff
        yy, xx = np.mgrid[0:self.H, 0:self.W]
        kill = fill_all & (~hull) & (yy > 538) & (xx > 700)
        plate_a = np.where(kill, 0.0, plate_a)
        plate_a = cv2.GaussianBlur(plate_a.astype(np.float32), (0, 0), 0.8)

        # --- layers at working scale (premultiplied) ---
        upper_mask = np.clip((CUT_Y + 14 - np.arange(self.H, dtype=np.float32)) / 28.0, 0, 1)[:, None]
        self.plate = _to_ws(_premul(plate_rgb, plate_a * upper_mask))
        self.legs = _to_ws(_premul(plate_rgb, plate_a * (1.0 - upper_mask)))
        # in the legs layer include the pre-removal image below the cut only; full alpha beneath the seam
        self.gun = _to_ws(_premul(rgb, a0 * m_gun_soft))
        self.lskin = _to_ws(_premul(rgb, a0 * m_lskin_soft))
        self.rskin = _to_ws(_premul(rgb, a0 * m_rskin_soft))
        head_rgb, head_a = rgb, a0 * m_head_soft
        self.mirror_head = mirror_head
        if mirror_head:
            # mirror about vertical axis x = mirror_axis (orig coords)
            M = np.float32([[-1, 0, 2*mirror_axis], [0, 1, 0]])
            hp = _premul(head_rgb, head_a)
            hp = cv2.warpAffine(hp, M, (self.W, self.H), flags=cv2.INTER_LINEAR)
            self.head = _to_ws(hp)
        else:
            self.head = _to_ws(_premul(head_rgb, head_a))
        self.shape = self.plate.shape[:2]   # (h, w) at working scale

    # ---------- geometry helpers (orig coords -> working-res affine) ----------
    @staticmethod
    def _S():
        return np.array([[WS, 0, 0], [0, WS, 0], [0, 0, 1]], np.float64)

    @staticmethod
    def _rot(angle_deg, cx, cy):
        a = np.deg2rad(angle_deg)
        c, s = np.cos(a), np.sin(a)
        # visual counter-clockwise for positive angle (y axis points down)
        R = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]], np.float64)
        T1 = np.array([[1, 0, cx], [0, 1, cy], [0, 0, 1]], np.float64)
        T0 = np.array([[1, 0, -cx], [0, 1, -cy], [0, 0, 1]], np.float64)
        return T1 @ R @ T0

    @staticmethod
    def _tr(dx, dy):
        return np.array([[1, 0, dx], [0, 1, dy], [0, 0, 1]], np.float64)

    def gun_matrix(self, phi, recoil=0.0, kick=0.0, off=(0.0, 0.0)):
        """orig->orig matrix for the gun group. phi: raise angle (deg), recoil in orig px,
        off: extra translation (orig px) that carries the rifle lower on the chest so it
        does not cover the flag patch."""
        ang = np.deg2rad(37.0 - phi - kick)
        back = np.array([-np.cos(ang), -np.sin(ang)])
        R = self._rot(phi + kick, *PIVOT_GUN)
        return self._tr(off[0], off[1]) @ self._tr(*(back * recoil)) @ R

    def skin_matrix(self, G):
        E = np.array([404.0, 452.0]); W0 = np.array([487.0, 443.0])
        W1 = (G @ np.array([W0[0], W0[1], 1.0]))[:2]
        v0, v1 = W0 - E, W1 - E
        a0, a1 = np.arctan2(v0[1], v0[0]), np.arctan2(v1[1], v1[0])
        s = np.linalg.norm(v1) / np.linalg.norm(v0)
        def R(a):
            c, sn = np.cos(a), np.sin(a)
            return np.array([[c, -sn, 0], [sn, c, 0], [0, 0, 1]])
        S = np.diag([s, 1.0, 1.0])
        return self._tr(*E) @ R(a1) @ S @ R(-a0) @ self._tr(*(-E))

    def _warp(self, layer, M_orig):
        M = (self._S() @ M_orig @ np.linalg.inv(self._S()))[:2]
        h, w = self.shape
        return cv2.warpAffine(layer, M.astype(np.float32), (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)

    @staticmethod
    def _over(dst, src, opacity=1.0):
        a = src[..., 3:4] * opacity
        dst[:] = src[..., :4] * opacity + dst * (1.0 - a)

    def render(self, phi=0.0, recoil=0.0, kick=0.0, lean=0.0, body_dx=0.0, body_dy=0.0,
               head_tilt=0.0, head_dy=0.0, rskin_alpha=None, gun_off=(0.0, 0.0)):
        """Return premultiplied RGBA float image at working scale (h, w, 4)."""
        h, w = self.shape
        up = np.zeros((h, w, 4), np.float32)
        self._over(up, self.plate)
        hm = self._tr(0, head_dy) @ self._rot(head_tilt, *NECK)
        self._over(up, self._warp(self.head, hm))
        G = self.gun_matrix(phi, recoil, kick, gun_off)
        ra = (1.0 - np.clip(phi / 9.0, 0, 1)) if rskin_alpha is None else rskin_alpha
        if ra > 0.01:
            self._over(up, self.rskin, ra)
        self._over(up, self._warp(self.lskin, self.skin_matrix(G)))
        self._over(up, self._warp(self.gun, G))
        # whole upper body: lean about the hips + bob
        U = self._tr(body_dx, body_dy) @ self._rot(lean, *HIP)
        up = self._warp(up, U)
        out = self.legs.copy()
        self._over(out, up)
        return out

    def crop_box_ws(self):
        return (int(300*WS), int(0*WS), int(900*WS), int(1312*WS))
