from sentence_transformers import SentenceTransformer, util
from config import SIMILARITY_THRESHOLD
import logging

logger = logging.getLogger(__name__)


class SimilarityChecker:

    def __init__(self):
        logger.info("Embedding modeli yukleniyor...")
        self.model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
        logger.info("Embedding modeli yuklendi")
        self._embedding_cache = {}

    def _get_embedding(self, text):
        if not text:
            return None
        text_key = text[:500]
        if text_key not in self._embedding_cache:
            self._embedding_cache[text_key] = self.model.encode(text_key, convert_to_tensor=True)
        return self._embedding_cache[text_key]

    def calculate_similarity(self, text1, text2):
        if not text1 or not text2:
            return 0.0
        try:
            emb1 = self._get_embedding(text1)
            emb2 = self._get_embedding(text2)
            if emb1 is None or emb2 is None:
                return 0.0
            similarity = util.cos_sim(emb1, emb2).item()
            return float(similarity)
        except Exception as e:
            logger.error(f"Benzerlik hesabi hatasi: {e}")
            return 0.0

    def find_similar_groups(self, articles):
        if len(articles) < 2:
            return [[a] for a in articles]
        texts = []
        for art in articles:
            text = f"{art.get('title', '')} {art.get('content', '')[:300]}"
            texts.append(text)
        logger.info(f"{len(texts)} haber icin embedding hesaplaniyor...")
        embeddings = self.model.encode(texts, convert_to_tensor=True, show_progress_bar=False)
        groups = []
        used = set()
        for i in range(len(articles)):
            if i in used:
                continue
            group = [articles[i]]
            used.add(i)
            for j in range(i + 1, len(articles)):
                if j in used:
                    continue
                sim = util.cos_sim(embeddings[i], embeddings[j]).item()
                if sim >= SIMILARITY_THRESHOLD:
                    group.append(articles[j])
                    used.add(j)
                    logger.info(f"Benzer haber ({sim:.1%}): '{articles[i].get('title', '')[:40]}' ~ '{articles[j].get('title', '')[:40]}'")
            groups.append(group)
        dup = sum(len(g) - 1 for g in groups)
        if dup > 0:
            logger.info(f"{len(articles)} haber -> {len(groups)} grup ({dup} benzer haber birlestirildi)")
        else:
            logger.info(f"{len(articles)} haberde benzer bulunamadi")
        return groups

    def clear_cache(self):
        self._embedding_cache.clear()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    checker = SimilarityChecker()
    t1 = "Izmit'te trafik kazasi: 3 kisi yaralandi"
    t2 = "Izmit merkezde meydana gelen trafik kazasinda 3 kisi yaralandi"
    t3 = "Kocaeli'de hava bugun gunesli olacak"
    s1 = checker.calculate_similarity(t1, t2)
    s2 = checker.calculate_similarity(t1, t3)
    thr = SIMILARITY_THRESHOLD
    print(f"Benzer: {s1:.2%} -> {'AYNI' if s1 >= thr else 'FARKLI'}")
    print(f"Farkli: {s2:.2%} -> {'AYNI' if s2 >= thr else 'FARKLI'}")
    articles = [
        {'title': "Izmit'te trafik kazasi: 3 yarali", 'content': 'Izmit merkezde kaza oldu', 'source': 'Cagdas Kocaeli'},
        {'title': "Izmit'te meydana gelen kazada 3 kisi yaralandi", 'content': "Izmit'te trafik kazasi yasandi", 'source': 'Ozgur Kocaeli'},
        {'title': "Gebze'de yangin panigi", 'content': 'Gebze ilcesinde cikan yangin', 'source': 'Ses Kocaeli'},
    ]
    groups = checker.find_similar_groups(articles)
    print(f"{len(articles)} haber -> {len(groups)} grup:")
    for idx, group in enumerate(groups):
        srcs = [a['source'] for a in group]
        print(f"  Grup {idx+1}: {group[0]['title'][:50]} | {', '.join(srcs)}")
