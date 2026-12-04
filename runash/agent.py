"""Small, bounded policy for suggesting live-commerce content actions."""

from typing import List

from .models import CommerceEvent, LiveSession, SuggestedAction


class CommerceAgent:
    """Recommend content actions without performing commerce transactions."""

    def recommend(self, session: LiveSession, event: CommerceEvent) -> List[SuggestedAction]:
        if event.event_type == "viewer_question":
            message = "Acknowledge the viewer and answer using verified product information."
            if event.text:
                message += f" Question: {event.text}"
            return [SuggestedAction(event.event_id + "-answer", "answer_question", message)]
        if event.event_type == "add_to_cart":
            return [SuggestedAction(event.event_id + "-demo", "show_product_detail", "Show the product detail most relevant to the current segment.")]
        if event.event_type == "low_inventory":
            return [SuggestedAction(
                event.event_id + "-offer-review",
                "suggest_offer_review",
                "Inventory is reported low. Verify stock and any offer with an authorized operator before mentioning it.",
                requires_approval=True,
            )]
        if event.event_type == "product_demo":
            return [SuggestedAction(event.event_id + "-scene", "prepare_scene", f"Prepare a clear demonstration of {session.product_name}.")]
        if event.event_type == "product_view":
            return [SuggestedAction(event.event_id + "-highlight", "highlight_product", f"Keep {session.product_name} visible and explain a verified feature.")]
        return []
