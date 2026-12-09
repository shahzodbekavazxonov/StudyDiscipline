# 🚀 Data Science, ML Engineering & AI Programming — 228 Kunlik Amaliyot

Ushbu repozitoriy **Data Science, Machine Learning va AI Programming** bo'yicha 6 bosqichli (228 kunlik) o'quv dasturi doirasidagi kunlik kodlarim, matematik amaliyotlarim va loyihalarim jamlanmasidir.

Intizomni (discipline) saqlash uchun maxsus **Telegram Nazoratchi Bot** (`tracker/discipline_bot.py`) ham lokal (Windows Task Scheduler), ham bulutda (**GitHub Actions 24/7**) har kuni faoliyatimni kuzatib boradi.


---

<!-- PROGRESS_START -->
## 📍 Hozirgi Holatim (Jonli Kuzatuv)

- **🏛 Joriy Bosqich:** **1-bosqich: Python va Matematik Poydevor** *(bosqichning 4/30-kuni)*
- **📅 Joriy Hafta:** 1-hafta: Python asoslari va Chiziqli Algebra
- **🎯 Navbatdagi Dars:** **4-kun / 228**
  - 💻 *Python (1.5 soat): Ma'lumot tuzilmalari (1-qism): List va Tuple, indekslash va kesish (slicing).*
  - 📐 *Matematika (1 soat): Matritsalarni ko'paytirish qoidalari (Matrix multiplication) — neyron tarmoqlarning asosi.*
- **🔥 Uzluksiz Streak:** **3 kun** *(Rekord: 3 kun)* | **❄️ Muzlatish (Freeze):** **1 ta**
- **⏱ Fokus Vaqti (Pomodoro):** **0.0 soat (0 sessiya)**
- **📊 Umumiy Progress:** `░░░░░░░░░░░░░░░░░░` **3/228 kun (1.3%)**

| Holat | Bosqich | Kunlar | Bajarilishi |
| :--- | :--- | :---: | :--- |
| 🟢 **JORIY** | **1-bosqich: Python va Matematik Poydevor** | `1–30` | `█░░░░░░░░░` **3/30** (10%) |
| ⚪ Navbatda | 2-bosqich: Data Analysis (Pandas, Vizualizatsiya, SQL) | `31–60` | `░░░░░░░░░░` **0/30** (0%) |
| ⚪ Navbatda | 3-bosqich: Klassik Machine Learning (Scikit-learn, Boosting) | `61–116` | `░░░░░░░░░░` **0/56** (0%) |
| ⚪ Navbatda | 4-bosqich: Deep Learning (PyTorch, CV, NLP, Transformers) | `117–172` | `░░░░░░░░░░` **0/56** (0%) |
| ⚪ Navbatda | 5-bosqich: Kasbiy Ixtisoslashuv (DS / MLOps / GenAI) | `173–228` | `░░░░░░░░░░` **0/56** (0%) |
<!-- PROGRESS_END -->

---

## 📅 O'quv Bosqichlari

| Bosqich | Yo'nalish | Kunlar | Yakuniy Natija |
| :--- | :--- | :--- | :--- |
| **1-bosqich** | Python asoslari va Matematika (Chiziqli Algebra, Analiz, Ehtimollar, NumPy) | 1–30-kunlar | NumPy'da noldan Linear Regression |
| **2-bosqich** | Data Analysis (Pandas, Data Cleaning, Vizualizatsiya, SQL) | 31–60-kunlar | To'liq EDA hisoboti va SQL biznes tahlil |
| **3-bosqich** | Klassik Machine Learning (Scikit-learn, XGBoost, LightGBM, CatBoost, SHAP) | 61–116-kunlar | Kaggle yechimi va ML Pipeline |
| **4-bosqich** | Deep Learning (PyTorch, Computer Vision, NLP, Transformers, Hugging Face) | 117–172-kunlar | Fine-tuned Transformer / CV modeli |
| **5-bosqich** | Ixtisoslashuv (DS / MLOps / GenAI & LLM Agents) | 173–228-kunlar | Production API yoki RAG + AI Agent |
| **6-bosqich** | Portfolio va Kaggle musobaqalari | Doimiy | 3–4 ta mukammal production loyiha |

---

## 🛠 Kunlik Ishlash Tartibi

1. **Soat 13:00 (1:00 PM):** Bot Telegramga bugungi kun mavzusini (1-qism va 2-qism) yuboradi.
2. Tegishli papkada (masalan, `1-bosqich/2-dars.py`) bugungi kodlarni yozaman.
3. Dars tugagach **`topshirish.bat`** faylini ikki marta bosaman (yoki terminalda `python tracker/discipline_bot.py --done --auto-push`):
   - Progress va 🔥 Streak yangilanadi;
   - Kodlar avtomatik GitHub'ga yuklanadi;
   - Telegramga tasdiq xabari boradi.
4. **Soat 21:50 (Lokal) va 22:00 (GitHub Actions):** Agar bugun hali kod yozilmagan bo'lsa, bot Telegramga qat'iy ogohlantirish yuboradi!

---

## ⚙️ Foydali Buyruqlar

```powershell
# Hozirgi holat, streak va bugungi darsni ko'rish:
python tracker/discipline_bot.py --status

# Telegram botni ulash (bir marta bajariladi):
python tracker/discipline_bot.py --setup <BOT_TOKEN>

# Bugungi eslatmani hoziroq sinab ko'rish:
python tracker/discipline_bot.py --remind --force
```
