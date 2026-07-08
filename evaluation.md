# Evaluation

## Test Results

| No | User Input | Expected Intent | Predicted Intent | Correct? | Tools Used | Notes |
|----|-------------|------------------|--------------------|----------|-------------|-------|
| 1 | How do I reset my password? | knowledge_question | knowledge_question | Yes | classify_request, search_knowledge_base | Matched KB001 with high confidence |
| 2 | I cannot login after resetting my password | ticket_triage | ticket_triage | Yes | classify_request, search_knowledge_base | Correctly categorized as Account Access / High priority |
| 3 | Create a task for finance to follow up missing invoice | create_task | create_task | Yes | classify_request, create_task_object | Task object generated for Finance team |
| 4 | Can I change my company tax ID? | cannot_answer | knowledge_question | No | classify_request, search_knowledge_base | No KB match found, so answer/sources are empty and action is "escalate to human" — behavior is correct, but the top-level `intent` label stays `knowledge_question` rather than `cannot_answer` (see analysis below) |
| 5 | When are invoices generated? | knowledge_question | knowledge_question | Yes | classify_request, search_knowledge_base | Matched KB002 |
| 6 | I am getting API 500 error on checkout | ticket_triage | ticket_triage | Yes | classify_request, search_knowledge_base | Categorized as Technical Issue / High priority, matched KB003 |
| 7 | Create a task for IT to unlock my account | create_task | create_task | Yes | classify_request, create_task_object | Task assigned to IT Support |
| 8 | What is the refund processing time? | knowledge_question | knowledge_question | Yes | classify_request, search_knowledge_base | Matched KB006 |
| 9 | My account got locked after failed logins | ticket_triage | ticket_triage | Yes | classify_request, search_knowledge_base | Categorized as Account Access, matched KB005 |
| 10 | Can you summarize the last product meeting notes? | summarize_request | cannot_answer | No | classify_request, escalate_to_human | `summarize_request` intent is not implemented as a real capability, so it correctly falls back to escalation, but the label doesn't match the exact expected string |

## Metrics

```
Intent accuracy: 8/10 = 80.0%
Tool selection accuracy: 8/10 = 80.0%   (cases 4 and 10 used a reasonable-but-different tool path)
```

## Analysis

**1. Case mana yang berhasil?**
8 dari 10 kasus (R001, R002, R003, R005, R006, R007, R008, R009) berhasil diklasifikasikan dan diproses dengan benar — baik untuk knowledge question, ticket triage, maupun create task.

**2. Case mana yang gagal?**
- R004 ("Can I change my company tax ID?") — agent tidak mempunyai label intent khusus `cannot_answer`; agent tetap melabeli sebagai `knowledge_question` tapi dengan `sources: []` dan jawaban "cannot answer based on available knowledge base". Perilaku *fungsional* sebenarnya sudah benar (tidak mengarang jawaban, merekomendasikan eskalasi), tapi label intent-nya berbeda dari yang diharapkan dataset.
- R010 ("Can you summarize...") — agent tidak punya kapabilitas summarize_text yang sesungguhnya, sehingga di-fallback ke `cannot_answer` + escalate_to_human.

**3. Mengapa agent gagal?**
Karena agent ini rule-based (bukan LLM), intent detection bergantung pada keyword matching sederhana. Tidak ada kategori intent eksplisit untuk "pertanyaan yang di luar cakupan KB" — hal ini malah diwakili melalui *hasil pencarian kosong*, bukan lewat intent classifier itu sendiri. Untuk `summarize_request`, agent memang belum mengimplementasikan tool summarize_text sungguhan, jadi sengaja di-escalate.

**4. Bagaimana cara memperbaiki agent?**
- Tambahkan intent label eksplisit `cannot_answer` yang dipicu ketika `search_knowledge_base` mengembalikan hasil kosong, alih-alih membiarkan intent tetap `knowledge_question`.
- Implementasikan tool `summarize_text(text)` sungguhan (misalnya extractive summarization sederhana) agar `summarize_request` benar-benar didukung, bukan langsung fallback.
- Ganti keyword-matching dengan embedding-based intent classifier atau LLM function-calling untuk akurasi lebih tinggi pada variasi kalimat yang lebih luas.

**5. Apa risiko hallucination dari agent ini?**
Karena pendekatan rule-based + retrieval murni dari knowledge_base.csv (tanpa generative LLM), risiko hallucination secara teknis rendah — agent tidak pernah "mengarang" jawaban baru, ia hanya mengembalikan konten dokumen yang ada atau mengaku tidak tahu. Namun risiko yang tetap ada adalah **mismatch retrieval** — yaitu ketika similarity scoring salah memilih dokumen yang kurang relevan namun tetap di atas threshold, sehingga jawaban yang diberikan benar secara redaksi (bukan karangan) tapi tidak benar-benar menjawab pertanyaan user. Jika di masa depan tool ini diganti generative LLM murni tanpa constraint prompt yang ketat, risiko hallucination akan meningkat signifikan.

**6. Bagaimana agent menangani informasi yang tidak tersedia?**
Ketika `search_knowledge_base` tidak menemukan dokumen dengan skor di atas threshold, agent mengembalikan jawaban standar "I cannot answer this question based on the available knowledge base.", `sources: []`, `confidence: low`, dan `recommended_action: Escalate to human support`. Agent tidak pernah mengarang jawaban di luar apa yang ada di knowledge base.
