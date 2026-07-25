from __future__ import annotations

from dataclasses import dataclass

from .models import ModelRoute


@dataclass(frozen=True)
class ModelRouter:
    plan_model: str = "gemini-2.5-pro"
    code_model: str = "claude-3-5-sonnet-latest"
    review_model: str = "gpt-4.1"

    def select(self, stage: str, *, issue_text: str = "", diff_size: str = "medium", risk: str = "medium") -> ModelRoute:
        text = f"{issue_text} {diff_size} {risk}".lower()
        if stage == "plan":
            return ModelRoute(
                provider="gemini",
                model=self.plan_model,
                stage=stage,
                rationale="Gemini is used for fast issue triage and plan synthesis.",
            )
        if stage == "code":
            provider = "claude" if len(text) > 120 or risk in {"high", "medium"} else "gpt-4.1"
            model = self.code_model if provider == "claude" else "gpt-4.1"
            return ModelRoute(
                provider=provider,
                model=model,
                stage=stage,
                rationale="Claude is preferred for implementation work; GPT-4.1 is used for smaller edits.",
            )
        return ModelRoute(
            provider="gpt-4.1",
            model=self.review_model,
            stage=stage,
            rationale="GPT-4.1 is used for the final review pass and PR readiness check.",
        )
