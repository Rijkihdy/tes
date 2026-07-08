# Internal Operations AI Agent

## 1. Deskripsi Singkat

Prototype **rule-based AI Agent** untuk automation internal operations. Agent ini menerima pertanyaan/instruksi dari user, mendeteksi intent, memilih tool yang sesuai (knowledge base search, classifier, atau task creator), lalu menghasilkan output terstruktur dalam format JSON lengkap dengan rekomendasi aksi lanjutan.

Agent mendukung 3 use case utama:
1. **Knowledge Base Question Answering**
2. **Ticket Triage**
3. **Task Automation Simulation**

## 2. Tech Stack

- Python 3 (standard library only — `csv`, `re`, `json`, `os`)
- Tidak menggunakan paid LLM API — pendekatan **rule-based + keyword/Jaccard similarity search** untuk menjaga agent bisa langsung dijalankan tanpa API key.
- Interface: CLI

## 3. Cara Menjalankan Project

```bash
cd internal-ops-ai-agent

# tidak ada dependency eksternal, langsung jalankan:
python3 main.py

# atau single-shot query:
python3 main.py "How do I reset my password?"

# menjalankan evaluasi terhadap sample_requests.csv
python3 run_eval.py
```

## 4. Penjelasan Agent Workflow

```
User Input
  → classify_request(user_input)      [intent, category, priority, confidence]
  → Routing berdasarkan intent:
       - knowledge_question → search_knowledge_base(query)
       - ticket_triage       → search_knowledge_base(query) + kategori/prioritas
       - create_task         → create_task_object(...)
       - lainnya             → escalate_to_human(reason)
  → validate_json_output(output)
  → Structured JSON Output + recommended_action
```

**Intent yang didukung:**
- `knowledge_question` — pertanyaan faktual yang bisa dijawab dari knowledge base
- `ticket_triage` — laporan masalah yang perlu dikategorikan & diprioritaskan
- `create_task` — permintaan pembuatan task/tindak lanjut
- `cannot_answer` (fallback) — request di luar cakupan (misalnya summarize_request yang belum diimplementasikan)

**Tools yang tersedia:** lihat bagian 5.

**Bagaimana agent memilih tool:**
Agent pertama-tama selalu memanggil `classify_request()` untuk menentukan intent, kategori, dan prioritas. Berdasarkan intent tersebut, agent melakukan routing ke tool yang relevan (KB search untuk pertanyaan faktual/tiket, task creator untuk permintaan task).

**Bagaimana agent menangani kasus yang tidak bisa dijawab:**
Jika `search_knowledge_base` tidak menemukan dokumen dengan skor kemiripan di atas threshold, agent mengembalikan jawaban standar "I cannot answer this question based on the available knowledge base." dengan `confidence: low` dan merekomendasikan eskalasi ke human support — bukan mengarang jawaban baru.

**Bagaimana agent menghindari jawaban yang tidak berbasis knowledge base:**
Agent tidak memiliki generative LLM yang bisa "mengarang" teks bebas — jawaban `answer` selalu berasal langsung dari field `content` di `knowledge_base.csv`. Jika tidak ada dokumen yang cukup relevan (di bawah threshold similarity), agent secara eksplisit menyatakan ketidaktahuannya alih-alih menebak jawaban.

## 5. Daftar Tools

| Tool | Fungsi |
|------|--------|
| `search_knowledge_base(query)` | Mencari dokumen paling relevan dari `knowledge_base.csv` menggunakan simple token-overlap similarity (dengan stemming ringan) |
| `classify_request(user_input)` | Menentukan intent, kategori, prioritas, dan confidence dari input user berbasis keyword rules |
| `create_task_object(user_input, assigned_team, priority)` | Membuat simulasi task object (tidak dikirim ke sistem eksternal) |
| `escalate_to_human(reason)` | *(optional tool)* Menandai request untuk eskalasi manual |
| `validate_json_output(output)` | *(optional tool)* Memvalidasi bahwa output agent memiliki semua field wajib |

## 6. Contoh Input dan Output

**Input:**
```
How do I reset my password?
```

**Output:**
```json
{
  "user_input": "How do I reset my password?",
  "intent": "knowledge_question",
  "tools_used": ["classify_request", "search_knowledge_base"],
  "result": {
    "answer": "Users can reset their password using the forgot password page. If reset fails, escalate to IT support.",
    "sources": [{"doc_id": "KB001", "title": "Password Reset Policy"}]
  },
  "confidence": "high",
  "recommended_action": "Answer user directly"
}
```

**Input:**
```
I cannot login after resetting my password.
```

**Output:**
```json
{
  "user_input": "I cannot login after resetting my password.",
  "intent": "ticket_triage",
  "tools_used": ["classify_request", "search_knowledge_base"],
  "result": {
    "category": "Account Access",
    "priority": "High",
    "answer": "Users can reset their password using the forgot password page. If reset fails, escalate to IT support.",
    "sources": [{"doc_id": "KB001", "title": "Password Reset Policy"}]
  },
  "confidence": "high",
  "recommended_action": "Escalate to IT Support if the issue persists"
}
```

## 7. Hasil Evaluasi

Lihat detail lengkap di [`evaluation.md`](evaluation.md).

```
Intent accuracy: 8/10 = 80.0%
Tool selection accuracy: 8/10 = 80.0%
```

## 8. Keterbatasan Sistem

- Rule-based classifier bergantung pada keyword matching sederhana — rentan salah klasifikasi untuk kalimat dengan struktur/vocab yang tidak terduga.
- `search_knowledge_base` menggunakan token-overlap similarity sederhana (bukan embedding semantik), sehingga sinonim atau parafrase yang jauh dari kata kunci KB bisa gagal ditemukan.
- Belum ada intent label eksplisit untuk "di luar cakupan KB" (`cannot_answer`) — saat ini diwakili lewat hasil pencarian kosong.
- Tool `summarize_text` belum diimplementasikan; request summarize akan di-escalate.
- Tidak ada memory/state antar request (setiap request diproses independen).

## 9. Ide Pengembangan Selanjutnya

- Ganti similarity search dengan embedding-based retrieval (misalnya `sentence-transformers` atau OpenAI/Gemini embeddings) untuk akurasi semantik lebih baik.
- Tambahkan intent classifier berbasis LLM function-calling agar lebih robust terhadap variasi bahasa natural.
- Implementasikan `summarize_text`, `extract_entities`, dan `generate_follow_up_question` sebagai tools tambahan.
- Tambahkan FastAPI endpoint agar agent bisa diintegrasikan ke sistem lain.
- Tambahkan logging & audit trail untuk setiap keputusan agent (untuk observability).
- Tambahkan unit test otomatis (pytest) untuk setiap tool.

---

## Catatan Asumsi & Keterbatasan (untuk submission)

- Dataset (`knowledge_base.csv`, `sample_requests.csv`) adalah data dummy yang dibuat sendiri sesuai spesifikasi study case.
- Tidak menggunakan API key/LLM berbayar apa pun — seluruh logic bersifat rule-based agar bisa langsung dijalankan reviewer tanpa setup tambahan.
- Task creation bersifat simulasi (`status: "simulated"`) dan tidak benar-benar mengirim data ke sistem eksternal manapun.
