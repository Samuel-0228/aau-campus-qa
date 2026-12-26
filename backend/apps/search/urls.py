from django.urls import path

from .views import BilingualSearchView, SimilarQuestionsView

urlpatterns = [
    path("search/", BilingualSearchView.as_view(), name="bilingual-search"),
    path("search/similar/", SimilarQuestionsView.as_view(), name="similar-questions"),
]
