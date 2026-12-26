from django.core.management.base import BaseCommand

from apps.qa.models import Question
from apps.search.normalizer import build_normalized_search_text
from apps.search.service import is_semantic_available, save_question_embedding


class Command(BaseCommand):
    help = "Rebuild normalized Amharic/English search_text (and pgvector embeddings if model is installed)."

    def handle(self, *args, **options):
        semantic = is_semantic_available()
        qs = Question.objects.select_related("course").prefetch_related("tags").all()
        updated = 0
        embedded = 0

        for q in qs:
            tags = [t.tag_name for t in q.tags.all()]
            norm = build_normalized_search_text(
                q.title,
                q.body_markdown,
                q.course.course_code if q.course else "",
                tags,
            )
            q.search_text = norm
            q.save(update_fields=["search_text"])
            updated += 1

            if semantic and save_question_embedding(q.question_id, f"{q.title}\n{q.body_markdown}"):
                embedded += 1

        self.stdout.write(
            f"Reindexed {updated} question(s). Semantic embeddings updated: {embedded} (model loaded: {semantic})."
        )
