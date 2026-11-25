from dataclasses import dataclass


@dataclass(frozen=True)
class Transfer:
    name: str
    cut: float
    toe_scale: float
    toe_offset: float
    log_scale: float
    log_offset: float
    linear_scale: float
    linear_offset: float
    base: float = 10.0


@dataclass(frozen=True)
class Camera:
    transfer: Transfer
    to_ap0: tuple

    def decode(self, values):
        import numpy as np

        t = self.transfer
        values = np.asarray(values)
        return np.where(
            values < t.cut,
            values * t.toe_scale + t.toe_offset,
            t.base ** (values * t.log_scale + t.log_offset) * t.linear_scale + t.linear_offset,
        )


sony_toe = 0.01125 / (171.2102946929 - 95)
slog3 = Transfer("S-Log3", 171.2102946929 / 1023, 1023 * sony_toe, -95 * sony_toe,
                 1023 / 261.5, -420 / 261.5, 0.19, -0.01)
logc3 = Transfer("LogC3 EI800", 0.149658, 1 / 5.367655, -0.092809 / 5.367655,
                 1 / 0.247190, -0.385537 / 0.247190, 1 / 5.555556, -0.052272 / 5.555556)
vlog = Transfer("V-Log", 0.181, 1 / 5.6, -0.125 / 5.6,
                1 / 0.241514, -0.598206 / 0.241514, 1, -0.00873)
acescct = Transfer("ACEScct", 0.155251141552511, 1 / 10.5402377416545,
                   -0.0729055341958355 / 10.5402377416545, 17.52, -9.72, 1, 0, base=2)

CAMERAS = {
    "sony-slog3-cine": Camera(slog3, (
        (0.638789, 0.272351, 0.0888599),
        (-0.00391591, 1.08807, -0.0841573),
        (-0.0299072, -0.0264326, 1.05634),
    )),
    "sony-slog3": Camera(slog3, (
        (0.752983, 0.14337, 0.103647),
        (0.0217077, 1.01532, -0.0370265),
        (-0.00941605, 0.00337042, 1.00605),
    )),
    "arri-logc3-ei800": Camera(logc3, (
        (0.680206, 0.236137, 0.083658),
        (0.085415, 1.01747, -0.102886),
        (0.002057, -0.062563, 1.06051),
    )),
    "panasonic-vlog": Camera(vlog, (
        (0.724383, 0.166748, 0.108497),
        (0.021354, 0.985138, -0.00631909),
        (-0.00923428, -0.00104295, 1.01027),
    )),
    "ACEScct": Camera(acescct, (
        (0.695452, 0.140679, 0.163869),
        (0.0447946, 0.859671, 0.0955343),
        (-0.00552588, 0.00402521, 1.0015),
    )),
}
