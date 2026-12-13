from enum import Enum

class VectorDBEnums(Enum):
    QDRANT = "QDRANT"

class DistancMethodEnums(Enum):
    COSINE = "cosine"
    DOT = "dot"
    EUCLIDEAN = "euclidean"