from app.embeddings.encoder import encoder


class TestEmbeddingEncoder:
    def test_encode_returns_correct_dimension(self):
        embedding = encoder.encode("hello world")
        assert isinstance(embedding, list)
        assert len(embedding) == 384

    def test_encode_consistency(self):
        a = encoder.encode("hello world")
        b = encoder.encode("hello world")
        assert a == b

    def test_encode_empty_string(self):
        embedding = encoder.encode("")
        assert len(embedding) == 384

    def test_encode_long_text(self):
        text = "word " * 1000
        embedding = encoder.encode(text)
        assert len(embedding) == 384

    def test_cosine_similarity_identical(self):
        vec = [1.0, 0.0, 0.0]
        score = encoder.cosine_similarity(vec, vec)
        assert abs(score - 1.0) < 1e-6

    def test_cosine_similarity_orthogonal(self):
        a = [1.0, 0.0, 0.0]
        b = [0.0, 1.0, 0.0]
        score = encoder.cosine_similarity(a, b)
        assert abs(score) < 1e-6

    def test_cosine_similarity_negative(self):
        a = [1.0, 0.0]
        b = [-1.0, 0.0]
        score = encoder.cosine_similarity(a, b)
        assert score < -0.99

    def test_cosine_similarity_zero_vector(self):
        a = [0.0, 0.0, 0.0]
        b = [1.0, 0.0, 0.0]
        score = encoder.cosine_similarity(a, b)
        assert score == 0.0

    def test_similar_prompts_higher_than_dissimilar(self):
        a = encoder.encode("What is RAG?")
        b = encoder.encode("Explain retrieval augmented generation")
        c = encoder.encode("How do I bake a chocolate cake?")
        sim_related = encoder.cosine_similarity(a, b)
        sim_unrelated = encoder.cosine_similarity(a, c)
        assert sim_related > sim_unrelated

    def test_different_prompts_lower_similarity(self):
        a = encoder.encode("What is RAG?")
        b = encoder.encode("How do I bake a chocolate cake?")
        score = encoder.cosine_similarity(a, b)
        assert score < 0.7

    def test_encode_batch(self):
        texts = ["hello", "world", "test"]
        embeddings = encoder.encode_batch(texts)
        assert len(embeddings) == 3
        assert all(len(e) == 384 for e in embeddings)

    def test_encode_batch_consistency(self):
        a = encoder.encode_batch(["hello"])[0]
        b = encoder.encode("hello")
        assert a == b
