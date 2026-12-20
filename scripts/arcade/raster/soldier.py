"""Reusable soldier sprite system.

Built on the layered rig from the first deliverable (sprite_rig.Rig): the uploaded character
image is cut into legs / torso plate / head / forearm / rifle layers and posed with affine
transforms. Nothing is redrawn or regenerated; the face, sunglasses, beard, uniform and flag
patch are the pixels of the original image.

Additions for the animation library:
  * two leg pieces that pivot at the crotch (march, run, jump-tuck, crouch)
  * a scarf / collar sway (small sine warp of the neck region)
  * a whole-sprite squash about the boots (crouch, landing)

All of it is puppet-style transformation of one image. It is not new artwork, and the poses
are not 'generated' poses.
"""
from __future__ import annotations

import cv2
import numpy as np

from .sprite_rig import Rig, HIP, NECK, WS

CROTCH = (558.0, 742.0)       # pivot for both leg pieces (orig coords)
FOOT_Y = 1295.0               # lowest boot pixel
SPLIT_X = 558.0               # gap centre between the legs


def _smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


class Soldier(Rig):
    def __init__(self, src, mirror_head=True):
        super().__init__(src, mirror_head=mirror_head)
        H, W = self.H, self.W
        yy = np.arange(H, dtype=np.float32)[:, None]
        xx = np.arange(W, dtype=np.float32)[None, :]
        f = 9.0
        mL = np.clip((SPLIT_X + f - xx) / (2 * f), 0, 1) * np.ones((H, 1), np.float32)
        vb = np.clip((yy - 690.0) / 40.0, 0, 1) * np.ones((1, W), np.float32)
        h, w = self.shape

        def to_ws(m):
            return cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA)[..., None]
        mL_w, vb_w = to_ws(mL), to_ws(vb)
        self.legs_static = self.legs * (1 - vb_w)
        self.legs_l = self.legs * (mL_w * vb_w)
        self.legs_r = self.legs * ((1 - mL_w) * vb_w)
        # scarf / collar sway region (orig coords)
        ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
        self._gx, self._gy = xs, ys
        oy, ox = ys / WS, xs / WS
        self._scarf_m = (_smooth(oy, 196, 232) * (1 - _smooth(oy, 330, 380))
                         * _smooth(ox, 470, 520) * (1 - _smooth(ox, 690, 730))).astype(np.float32)

    def _leg_matrix(self, rot, lift, sy):
        S = np.diag([1.0, sy, 1.0])
        C = self._tr(*CROTCH)
        Ci = self._tr(-CROTCH[0], -CROTCH[1])
        return self._tr(0, -lift) @ C @ self._rot(rot, 0, 0) @ S @ Ci

    def _sway(self, layer, amp, phase):
        if amp == 0:
            return layer
        dx = (amp * WS) * np.sin(self._gy / (WS * 34.0) - phase) * self._scarf_m
        return cv2.remap(layer, self._gx - dx, self._gy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)

    def pose(self, phi=0.0, recoil=0.0, kick=0.0, lean=0.0, body_dx=0.0, body_dy=0.0, head_tilt=0.0, head_dy=0.0,
             gun_off=(0.0, 0.0), rskin_alpha=None, scarf=0.0, scarf_phase=0.0,
             legs_l=(0.0, 0.0, 1.0), legs_r=(0.0, 0.0, 1.0), squash=1.0, hide_gun=False):
        """Render the soldier. legs_* = (rotation deg, lift px, vertical scale). squash scales the
        whole figure vertically about the boots. Returns premultiplied RGBA float at working scale."""
        h, w = self.shape
        up = np.zeros((h, w, 4), np.float32)
        self._over(up, self._sway(self.plate, scarf, scarf_phase))
        hm = self._tr(0, head_dy) @ self._rot(head_tilt, *NECK)
        self._over(up, self._warp(self.head, hm))
        G = self.gun_matrix(phi, recoil, kick, gun_off)
        ra = (1.0 - np.clip(phi / 9.0, 0, 1)) if rskin_alpha is None else rskin_alpha
        if ra > 0.01:
            self._over(up, self.rskin, ra)
        if not hide_gun:
            self._over(up, self._warp(self.lskin, self.skin_matrix(G)))
            self._over(up, self._warp(self.gun, G))
        U = self._tr(body_dx, body_dy) @ self._rot(lean, *HIP)
        up = self._warp(up, U)
        out = self.legs_static.copy()
        self._over(out, self._warp(self.legs_l, self._leg_matrix(*legs_l)))
        self._over(out, self._warp(self.legs_r, self._leg_matrix(*legs_r)))
        self._over(out, up)
        if squash != 1.0:
            S = self._tr(0, FOOT_Y) @ np.diag([1.0, squash, 1.0]) @ self._tr(0, -FOOT_Y)
            out = self._warp(out, S)
        return out

    @staticmethod
    def to_rgba(premul: np.ndarray, scale_out: float) -> np.ndarray:
        """Premultiplied working-scale float RGBA -> straight uint8 RGBA at ``scale_out`` x original size."""
        k = scale_out / WS
        h, w = premul.shape[:2]
        sm = cv2.resize(premul, (max(1, int(round(w * k))), max(1, int(round(h * k)))), interpolation=cv2.INTER_AREA)
        a = np.clip(sm[..., 3:4], 0, 1)
        rgb = np.where(a > 1e-4, sm[..., :3] / np.maximum(a, 1e-4), 0)
        return np.dstack([np.clip(rgb, 0, 255), a * 255]).astype(np.uint8)

    @staticmethod
    def crop_bbox(rgba: np.ndarray, pad: int = 2):
        a = rgba[..., 3]
        ys, xs = np.where(a > 8)
        return max(xs.min() - pad, 0), max(ys.min() - pad, 0), xs.max() + pad + 1, ys.max() + pad + 1
