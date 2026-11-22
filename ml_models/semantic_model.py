from functools import lru_cache
from pathlib import Path

from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity


MODEL_PATH = (
    Path(__file__).resolve().parent.parent
    / "models"
    / "all-MiniLM-L6-v2"
)


@lru_cache(maxsize=1)
def load_semantic_model():
    return SentenceTransformer(str(MODEL_PATH))


def calculate_ml_similarity(resume_text, job_description):

    if not resume_text or not job_description:
        return 0.0

    resume_text = resume_text.strip()
    job_description = job_description.strip()

    if not resume_text or not job_description:
        return 0.0

    model = load_semantic_model()

    embeddings = model.encode(
        [resume_text, job_description],
        convert_to_numpy=True
    )

    similarity = cosine_similarity(
        embeddings[0].reshape(1, -1),
        embeddings[1].reshape(1, -1)
    )[0][0]

    return round(float(similarity) * 100, 2)