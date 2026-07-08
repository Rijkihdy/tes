# Task 4: Prompt Engineering (untuk referensi jika ingin swap ke LLM)

Agent ini saat ini berjalan **rule-based** (tidak memanggil LLM API) agar tidak butuh API key dan bisa langsung dijalankan reviewer. Namun berikut prompt yang bisa dipakai jika `classify_request()` ingin diganti pemanggilan LLM:

```
You are an internal operations AI agent.

Your job is to help internal teams answer questions, classify user requests,
and create simulated task objects.

You have access to these tools:
1. search_knowledge_base(query)
2. classify_request(user_input)
3. create_task_object(user_input, assigned_team, priority)

Rules:
- Always classify the user input before deciding the final action.
- Use the knowledge base when the user asks for factual, policy-related,
  billing, account, technical, product, or data-related information.
- Do not answer using external knowledge.
- If the knowledge base does not contain enough information, say that you
  cannot answer based on the available knowledge base.
- Do not fabricate sources.
- Always return valid JSON.
- Always include: user_input, intent, tools_used, result, confidence,
  and recommended_action.
```

Cara agent rule-based ini mengambil keputusan (sebagai pengganti prompt di atas):
1. `classify_request()` mencocokkan keyword pada input user terhadap daftar keyword per kategori (Account Access, Billing, Technical Issue, Product Question, Data Request) untuk menentukan `category`.
2. Intent ditentukan lewat urutan pengecekan: indikator task ("create a task", "follow up") → indikator masalah ("cannot", "error", "issue") → indikator ringkasan ("summarize") → default ke `knowledge_question`.
3. Priority ditentukan dari kata kunci urgensi ("cannot", "locked", "500", dll) dan jenis intent.
4. Confidence dihitung dari jumlah keyword yang cocok (semakin banyak match, semakin tinggi confidence).
