"""
config.py — All weights, constants, and keyword lists in one place.
Change scoring behaviour by editing values here, not inside scorer files.
"""

from datetime import datetime

# Scoring weights (must sum to 1.0)
WEIGHTS = {
    "title":      0.25,
    "skills":     0.25,
    "career":     0.20,
    "experience": 0.10,
    "education":  0.05,
    "behavioral": 0.15,
}

assert abs(sum(WEIGHTS.values()) - 1.0) < 1e-9, "Weights must sum to 1.0"

# Reference date for recency calculations
TODAY = datetime(2025, 1, 1)

# Title signals
GOOD_TITLES = {
    "ai engineer", "ml engineer", "machine learning engineer",
    "applied scientist", "research engineer", "nlp engineer",
    "search engineer", "data scientist", "senior engineer",
    "software engineer", "ai researcher", "recommendation engineer",
    "ranking engineer", "retrieval engineer", "applied ml",
    "applied ai", "founding engineer",
}

BAD_TITLES = {
    "hr manager", "content writer", "marketing manager", "graphic designer",
    "accountant", "civil engineer", "mechanical engineer", "sales executive",
    "customer support", "business analyst", "operations manager", "recruiter",
    "teacher", "nurse", "doctor", "lawyer",
}

# Skill signals
CORE_SKILLS = {
    # Embeddings / retrieval
    "sentence-transformers", "sentence transformers", "embeddings",
    "dense retrieval", "semantic search", "embedding", "bge", "e5",
    "text embeddings",
    # Vector DBs
    "pinecone", "weaviate", "qdrant", "milvus", "faiss", "opensearch",
    "elasticsearch", "vector database", "vector db", "pgvector",
    # LLMs / NLP
    "llm", "large language model", "transformers", "bert", "gpt", "rag",
    "retrieval augmented generation", "nlp", "natural language processing",
    "hugging face", "huggingface",
    # Ranking / evaluation
    "ranking", "retrieval", "information retrieval", "ndcg", "mrr", "map",
    "learning to rank", "reranking", "re-ranking", "bm25", "hybrid search",
    "recommendation system", "recommender",
    # Fine-tuning
    "fine-tuning", "fine tuning", "lora", "qlora", "peft", "finetuning",
    # Core ML stack
    "pytorch", "tensorflow", "sklearn", "scikit-learn", "xgboost",
    "machine learning", "deep learning", "neural network",
    # Python
    "python",
}

# Must-have sub-signals (checked individually for bonus scoring)
MUST_HAVE_SKILLS = {
    "embeddings":  ["embedding", "sentence-transformer", "semantic search", "bge", "e5"],
    "vector_db":   ["pinecone", "weaviate", "qdrant", "milvus", "faiss", "vector", "opensearch"],
    "python":      ["python"],
    "ranking_eval":["ranking", "retrieval", "ndcg", "mrr", "recommendation", "rerank"],
    "llm":         ["llm", "rag", "transformers", "hugging", "gpt", "bert", "nlp"],
}

MUST_HAVE_WEIGHTS = {
    "embeddings":   0.30,
    "vector_db":    0.20,
    "python":       0.20,
    "ranking_eval": 0.15,
    "llm":          0.15,
}

# Skills that suggest wrong domain (CV/Speech/Robotics)
WRONG_DOMAIN_SKILLS = {
    "computer vision", "image classification", "object detection", "yolo",
    "opencv", "image segmentation", "speech recognition", "tts", "asr",
    "text-to-speech", "robotics", "ros", "slam",
}
# Career signals

CONSULTING_COMPANIES = {
    "tcs", "infosys", "wipro", "accenture", "cognizant", "capgemini",
    "tech mahindra", "hcl", "mphasis", "hexaware", "mindtree",
    "l&t infotech", "ltimindtree", "persistent systems",
}

DEPLOYMENT_KEYWORDS = [
    "production", "deployed", "shipped", "scaled", "real users",
    "million", "k users", "latency", "inference", "serving",
]

ML_KEYWORDS = [
    "embedding", "retrieval", "ranking", "recommendation", "nlp",
    "transformer", "llm", "vector", "search", "semantic",
    "fine-tun", "rag", "rerank", "faiss", "pytorch", "tensorflow",
    "a/b test", "evaluation", "ndcg", "offline", "online",
]

HANDS_ON_KEYWORDS = [
    "built", "implemented", "wrote", "developed", "shipped",
    "coded", "python", "pytorch", "designed and built",
]

# Education signals

RELEVANT_FIELDS = {
    "computer science", "cs", "information technology", "it",
    "machine learning", "artificial intelligence", "data science",
    "statistics", "mathematics", "physics", "electrical engineering",
    "electronics", "computational", "software engineering",
}

TIER_SCORES = {
    "tier_1": 1.0, "tier_2": 0.8, "tier_3": 0.6,
    "tier_4": 0.4, "unknown": 0.5,
}

POSTGRAD_DEGREES = {"m.tech", "m.e.", "ms", "m.s.", "phd", "m.sc"}
UNDERGRAD_DEGREES = {"b.tech", "b.e.", "be", "bs", "b.s."}

# Location signals

INDIA_PREFERRED_LOCATIONS = {
    "pune", "noida", "delhi", "hyderabad", "mumbai", "bangalore",
    "bengaluru", "gurgaon", "gurugram", "chennai", "kolkata", "india",
}


# Behavioral signal weights (within the behavioral component)
BEHAVIORAL_WEIGHTS = {
    "activity":     0.25,
    "open_to_work": 0.15,
    "response_rate":0.15,
    "location":     0.15,
    "notice_period":0.10,
    "github":       0.10,
    "interview_cr": 0.05,
    "completeness": 0.05,
}

assert abs(sum(BEHAVIORAL_WEIGHTS.values()) - 1.0) < 1e-9

# Honeypot thresholds
HONEYPOT_SCORE = 0.001          # Score assigned to flagged profiles
MAX_DURATION_DISCREPANCY_MONTHS = 24
MIN_EXPERT_ZERO_DURATION_COUNT = 5
MIN_CAREER_MONTHS_RATIO = 0.3   # career months must be >= YoE * 12 * this
