from dataclasses import dataclass


@dataclass(frozen=True)
class PullbackReview:
    level: str
    message: str
    allow_auto_buy: bool = False


def review_position_drawdown(loss_pct: float, score: int, is_core: bool) -> PullbackReview:
    """Identify deep pullbacks. V2.5 Test remains conservative: no blind auto-buy."""
    if loss_pct < 0.20:
        return PullbackReview("NONE", "No deep pullback")
    if loss_pct >= 0.45:
        return PullbackReview("MANUAL", "Drawdown >=45%; manual fundamental review required")
    if loss_pct >= 0.35:
        if score >= 82:
            return PullbackReview("CANDIDATE", "Drawdown >=35% and score strong; manual staged-buy review")
        return PullbackReview("RISK", "Drawdown >=35% but score is not strong enough")
    if loss_pct >= 0.30:
        if is_core and score >= 75:
            return PullbackReview("WATCH", "Core drawdown >=30%; watch for stabilization before staged buy")
        return PullbackReview("WATCH", "Drawdown >=30%; observe, no automatic averaging down")
    return PullbackReview("WATCH", "Drawdown >=20%; monitor for stabilization")
