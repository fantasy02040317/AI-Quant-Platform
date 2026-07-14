from dataclasses import dataclass


@dataclass(frozen=True)
class CoreReview:
    level: str
    message: str


def review_core_drawdown(loss_pct: float) -> CoreReview:
    """Classify a core position drawdown without automatically averaging down."""
    if loss_pct >= 0.35:
        return CoreReview("CRITICAL", "Core drawdown >=35%; thesis and position size must be reviewed")
    if loss_pct >= 0.25:
        return CoreReview("HIGH", "Core drawdown >=25%; manual review before any accumulation")
    if loss_pct >= 0.20:
        return CoreReview("WATCH", "Core drawdown >=20%; automatic selling disabled, review required")
    return CoreReview("NORMAL", "Core drawdown within review threshold")
