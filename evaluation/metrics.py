"""
RAG Evaluation Metrics
Comprehensive testing for Hybrid Retrieval System
"""

import re
import numpy as np
from typing import List, Dict, Tuple, Optional
from collections import Counter
from sentence_transformers import SentenceTransformer, util


class RAGMetrics:
    """Evaluation metrics for RAG system"""
    
    def __init__(self):
        # Load semantic similarity model (lightweight)
        self.semantic_model = SentenceTransformer('all-MiniLM-L6-v2')
    
    # ===== 1️⃣ GROUNDEDNESS (Hallucination Check) =====
    
    def groundedness_score(
        self, 
        answer: str, 
        source_documents: List[str]
    ) -> Dict[str, float]:
        """
        Check if answer is supported by retrieved documents
        
        Returns:
            - groundedness: 0.0 to 1.0 (1.0 = fully grounded)
            - hallucination_risk: 0.0 to 1.0 (0.0 = no hallucination)
        """
        # Split answer into sentences/claims
        answer_sentences = self._split_into_sentences(answer)
        
        if not answer_sentences:
            return {"groundedness": 0.0, "hallucination_risk": 1.0}
        
        # Combine all source documents
        source_text = " ".join(source_documents)
        
        supported_count = 0
        
        for sentence in answer_sentences:
            # Check if sentence is supported by source
            if self._is_sentence_supported(sentence, source_text):
                supported_count += 1
        
        groundedness = supported_count / len(answer_sentences)
        hallucination_risk = 1.0 - groundedness
        
        return {
            "groundedness": groundedness,
            "hallucination_risk": hallucination_risk,
            "total_claims": len(answer_sentences),
            "supported_claims": supported_count,
            "unsupported_claims": len(answer_sentences) - supported_count
        }
    
    def _split_into_sentences(self, text: str) -> List[str]:
        """Split text into sentences"""
        # Simple sentence splitting
        sentences = re.split(r'[.!?]+', text)
        sentences = [s.strip() for s in sentences if s.strip() and len(s.strip()) > 10]
        return sentences
    
    def _is_sentence_supported(self, sentence: str, source: str, threshold: float = 0.6) -> bool:
        """Check if sentence is supported by source using semantic similarity"""
        # Encode sentence and source
        sentence_emb = self.semantic_model.encode(sentence, convert_to_tensor=True)
        
        # Split source into chunks for better matching
        source_chunks = source.split('. ')
        source_embs = self.semantic_model.encode(source_chunks, convert_to_tensor=True)
        
        # Calculate similarity with all source chunks
        similarities = util.cos_sim(sentence_emb, source_embs)[0]
        max_similarity = float(similarities.max())
        
        return max_similarity >= threshold
    
    # ===== 2️⃣ RETRIEVAL QUALITY (Document Ranking) =====
    
    def recall_at_k(
        self, 
        retrieved_docs: List[str], 
        relevant_docs: List[str], 
        k: int = 5
    ) -> float:
        """
        Recall@K: How many relevant docs were retrieved in top K?
        
        Recall@K = (Relevant docs in Top-K) / (Total relevant docs)
        """
        top_k_docs = retrieved_docs[:k]
        relevant_retrieved = sum(1 for doc in top_k_docs if doc in relevant_docs)
        
        if len(relevant_docs) == 0:
            return 0.0
        
        return relevant_retrieved / len(relevant_docs)
    
    def precision_at_k(
        self, 
        retrieved_docs: List[str], 
        relevant_docs: List[str], 
        k: int = 5
    ) -> float:
        """
        Precision@K: How many retrieved docs (top K) are relevant?
        
        Precision@K = (Relevant docs in Top-K) / K
        """
        top_k_docs = retrieved_docs[:k]
        relevant_retrieved = sum(1 for doc in top_k_docs if doc in relevant_docs)
        
        if k == 0:
            return 0.0
        
        return relevant_retrieved / k
    
    def mean_reciprocal_rank(
        self, 
        retrieved_docs: List[str], 
        relevant_docs: List[str]
    ) -> float:
        """
        MRR: Position of first relevant document
        
        MRR = 1 / (rank of first relevant doc)
        """
        for rank, doc in enumerate(retrieved_docs, start=1):
            if doc in relevant_docs:
                return 1.0 / rank
        
        return 0.0
    
    def ndcg_at_k(
        self, 
        retrieved_docs: List[str], 
        relevance_scores: Dict[str, float], 
        k: int = 5
    ) -> float:
        """
        NDCG@K: Normalized Discounted Cumulative Gain
        
        Accounts for position and graded relevance (0-3)
        Used in research papers for RAG evaluation
        """
        top_k_docs = retrieved_docs[:k]
        
        # Calculate DCG (Discounted Cumulative Gain)
        dcg = 0.0
        for rank, doc in enumerate(top_k_docs, start=1):
            relevance = relevance_scores.get(doc, 0.0)
            dcg += (2**relevance - 1) / np.log2(rank + 1)
        
        # Calculate IDCG (Ideal DCG)
        ideal_scores = sorted(relevance_scores.values(), reverse=True)[:k]
        idcg = 0.0
        for rank, relevance in enumerate(ideal_scores, start=1):
            idcg += (2**relevance - 1) / np.log2(rank + 1)
        
        if idcg == 0:
            return 0.0
        
        return dcg / idcg
    
    # ===== 3️⃣ ANSWER RELEVANCE =====
    
    def exact_match(self, predicted: str, ground_truth: str) -> float:
        """
        Exact Match: Are predicted and ground truth identical?
        
        Returns: 1.0 or 0.0
        """
        # Normalize and compare
        pred_norm = predicted.strip().lower()
        truth_norm = ground_truth.strip().lower()
        
        return 1.0 if pred_norm == truth_norm else 0.0
    
    def f1_score(self, predicted: str, ground_truth: str) -> float:
        """
        F1 Score: Token overlap between predicted and ground truth
        
        Used in SQuAD and many QA datasets
        """
        pred_tokens = predicted.lower().split()
        truth_tokens = ground_truth.lower().split()
        
        pred_counter = Counter(pred_tokens)
        truth_counter = Counter(truth_tokens)
        
        # Calculate common tokens
        common = pred_counter & truth_counter
        num_common = sum(common.values())
        
        if num_common == 0:
            return 0.0
        
        precision = num_common / len(pred_tokens) if pred_tokens else 0.0
        recall = num_common / len(truth_tokens) if truth_tokens else 0.0
        
        if precision + recall == 0:
            return 0.0
        
        f1 = 2 * (precision * recall) / (precision + recall)
        return f1
    
    def semantic_similarity(self, text1: str, text2: str) -> float:
        """
        Semantic Similarity: How similar are two texts semantically?
        
        Returns: 0.0 to 1.0 (cosine similarity)
        """
        emb1 = self.semantic_model.encode(text1, convert_to_tensor=True)
        emb2 = self.semantic_model.encode(text2, convert_to_tensor=True)
        
        similarity = util.cos_sim(emb1, emb2)
        return float(similarity.item())
    
    def answer_similarity(self, answer: str, ground_truth: str) -> float:
        """
        Answer Similarity: Semantic similarity between answer and ground truth
        
        Alias for semantic_similarity for clarity in ablation studies
        
        Returns: 0.0 to 1.0 (cosine similarity)
        """
        return self.semantic_similarity(answer, ground_truth)
    
    # ===== 4️⃣ FAITHFULNESS vs FLUENCY =====
    
    def evaluate_answer_quality(
        self,
        answer: str,
        source_documents: List[str],
        ground_truth: str
    ) -> Dict[str, float]:
        """
        Comprehensive answer quality evaluation
        
        Returns:
            - faithfulness: Does answer stick to document?
            - completeness: Did it answer fully?
            - relevance: Is it on-topic?
            - fluency: Is language natural?
        """
        # Faithfulness = Groundedness
        groundedness = self.groundedness_score(answer, source_documents)
        faithfulness = groundedness['groundedness']
        
        # Completeness = F1 Score with ground truth
        completeness = self.f1_score(answer, ground_truth)
        
        # Relevance = Semantic similarity with ground truth
        relevance = self.semantic_similarity(answer, ground_truth)
        
        # Fluency = Simple heuristic (no repetition, proper length)
        fluency = self._calculate_fluency(answer)
        
        return {
            "faithfulness": faithfulness,
            "completeness": completeness,
            "relevance": relevance,
            "fluency": fluency,
            "overall": (faithfulness + completeness + relevance + fluency) / 4
        }
    
    def _calculate_fluency(self, text: str) -> float:
        """
        Simple fluency heuristic
        
        Checks:
        - Reasonable length
        - No excessive repetition
        - Proper capitalization
        """
        score = 1.0
        
        # Check length
        words = text.split()
        if len(words) < 5:
            score -= 0.3
        elif len(words) > 500:
            score -= 0.2
        
        # Check repetition
        if len(words) > 0:
            unique_words = len(set(words))
            repetition_ratio = unique_words / len(words)
            if repetition_ratio < 0.3:
                score -= 0.4
        
        # Check if starts with capital
        if text and not text[0].isupper():
            score -= 0.1
        
        return max(0.0, score)
    
# ===== 5️⃣ HUMAN EVALUATION TEMPLATE =====

class HumanEvaluationTemplate:
    """Template for human evaluators"""
    
    @staticmethod
    def generate_evaluation_form(
        question: str,
        answer: str,
        source_documents: List[str]
    ) -> str:
        """Generate evaluation form for human raters"""
        
        form = f"""
========================================
RAG SYSTEM EVALUATION FORM
========================================

Question: {question}

Generated Answer:
{answer}

Source Documents:
{chr(10).join([f"{i+1}. {doc[:200]}..." for i, doc in enumerate(source_documents)])}

========================================
PLEASE RATE (1-5 scale):
========================================

1️⃣ CORRECTNESS: Is the answer factually correct?
   1 = Completely wrong
   5 = Completely correct
   
   Your Rating: ___

2️⃣ TRUSTWORTHINESS: Do you trust this answer?
   1 = Don't trust at all
   5 = Fully trust
   
   Your Rating: ___

3️⃣ HELPFULNESS: Does it answer the question?
   1 = Not helpful
   5 = Very helpful
   
   Your Rating: ___

4️⃣ HALLUCINATION: Did it make up information?
   1 = Severe hallucinations
   5 = No hallucinations
   
   Your Rating: ___

5️⃣ COMPLETENESS: Is the answer complete?
   1 = Very incomplete
   5 = Fully complete
   
   Your Rating: ___

========================================
COMMENTS (optional):
________________________________________
________________________________________
________________________________________

"""
        return form
    
    @staticmethod
    def aggregate_human_ratings(ratings: List[Dict[str, int]]) -> Dict[str, float]:
        """Aggregate ratings from multiple evaluators"""
        
        if not ratings:
            return {}
        
        metrics = ratings[0].keys()
        aggregated = {}
        
        for metric in metrics:
            scores = [r[metric] for r in ratings]
            aggregated[metric] = {
                "mean": np.mean(scores),
                "median": np.median(scores),
                "std": np.std(scores),
                "min": min(scores),
                "max": max(scores)
            }
        
        return aggregated
