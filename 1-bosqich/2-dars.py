# ======================================================================
# 🎯 2-KUN | 1-bosqich: Dasturlash va Matematik Poydevor
# 📅 1-hafta: Python asoslari va Chiziqli Algebra | Sana: 2026-12-09
# ======================================================================
# 💻 1-QISM: Python (1.5 soat): Shart operatorlari (if, elif, else) va mantiqiy amallar (and, or, not).
# 📐 2-QISM: Matematika (1 soat): Skalyar ko'paytma (Dot product) va uning geometrik ma'nosi (vektorlar orasidagi burchak).
# 📖 To'liq darslik va test: 2-darslik.html faylini brauzerda oching!
# ======================================================================


# ----------------------------------------------------------------------
# 📝 1-MASALA [Oson]: Talaba Bahosini Aniqlash
# Shart: Foydalanuvchidan talabaning imtihon ballini (0-100) kiriting. if/elif/else yordamida: 90-100 bo'lsa 'A', 80-89 bo'lsa 'B', 70-79 bo'lsa 'C', 60-69 bo'lsa 'D', 60 dan past bo'lsa 'F' chiqaruvchi dastur yozing. Manfiy yoki 100 dan katta son kiritilsa 'Noto'g'ri ball' xabarini chiqarsin.
# Namuna: Kirish: 85 -> Chiqish: Baho: B
# ----------------------------------------------------------------------
# Yechimingizni shu yerga yozing:
# baho=int(input("Talabaning imtihon ballini kiriting (0-100): "))
# if baho < 0 or baho > 100:
#     print("Noto'g'ri ball")
# elif baho >= 90:
#     print("Baho: A")
# elif baho >= 80:
#     print("Baho: B")
# elif baho >= 70:
#     print("Baho: C")
# elif baho >= 60:
#     print("Baho: D")
# else:
#     print("Baho: F")


# ----------------------------------------------------------------------
# 📝 2-MASALA [O'rta]: Kabisa Yilini Aniqlash Mexanizmi
# Shart: Foydalanuvchi kiritgan yil kabisa yili (Leap Year) ekanligini aniqlovchi dastur yozing. Qoida: Yil 4 ga qoldiqsiz bo'linishi kerak, LEKIN 100 ga bo'linsa kabisa emas, faqat 400 ga bo'linsagina kabisa yili hisoblanadi.
# Namuna: Kirish: 2000 -> Chiqish: Kabisa yili | Kirish: 1900 -> Chiqish: Oddiy yil
# ----------------------------------------------------------------------
# Yechimingizni shu yerga yozing:

# yil=int(input("Yilni kiriting: "))
# if yil%4==0:
#     if yil%100==0:
#         if yil%400==0:
#             print("Kabisa yili")
#         else:
#             print("Oddiy yil")
#     else:
#         print("Kabisa yili")
# else:
#     print("Oddiy yil")

# ----------------------------------------------------------------------
# 📝 3-MASALA [O'rta]: Murakkab Tizimga Kirish Validatsiyasi
# Shart: Foydalanuvchi nomi (username), parol va foydalanuvchi roli ('admin' yoki 'user') berilgan. Agar username 'admin' va parol 'secret123' bo'lsa yoki rol 'superuser' bo'lsa, 'Ruxsat berildi' deb chiqarsin. Aks holda 'Kirish rad etildi' chiqarsin.
# Namuna: Kirish: username='guest', password='123', role='superuser' -> Chiqish: Ruxsat berildi
# ----------------------------------------------------------------------
# Yechimingizni shu yerga yozing:
# username='guest'
# password='123'
# role='superuser'
# print("Kirish rad etildi") if not ((username == 'admin' and password == 'secret123') or role == 'superuser') else print("Ruxsat berildi")

# ----------------------------------------------------------------------
# 📝 4-MASALA [Matematika -> Kod]: N-o'lchamli Vektorlar Skalyar Ko'paytmasi
# Shart: Ikkita ixtiyoriy uzunlikdagi sonlar ro me me'yxatini (vektorlarni) qabul qiladigan `dot_product(v1, v2)` funksiyasini yozing. Agar vektorlar o'lchami (uzunligi) teng bo'lmasa, funksiya None qaytarsin.
# Namuna: Kirish: v1=[1, 3], v2=[4, -2] -> Chiqish: -2
# ----------------------------------------------------------------------
# Yechimingizni shu yerga yozing:
# kirish_v1 = [1, 3]
# kirish_v2 = [4, -2]
# if len(kirish_v1) == len(kirish_v2):
#     result = sum(a * b for a, b in zip(kirish_v1, kirish_v2))
#     print(result)
# else:
#     print(None)

# ----------------------------------------------------------------------
# 📝 5-MASALA [Mini-Challenge]: Matnlar O'xshashligi Indeksi (Simple Document Similarity)
# Shart: Dasturga ikkita matn berilgan. Har bir matndagi so me'zlar chastotasidan iborat 3 ta tayanch so'z o'lchami berilgan: v1 = [matn1_python_soni, matn1_ai_soni, matn1_data_soni] va v2 = [matn2_python_soni, matn2_ai_soni, matn2_data_soni]. Ikki vektor orasidagi kosinus o'xshashligini hisoblang va o'xshashlik 0.8 dan yuqori bo'lsa 'Juda o'xshash', 0.4-0.8 bo'lsa 'O'rta o'xshash', aks holda 'Har xil' deb chiqaring.
# Namuna: Kirish: v1=[5, 2, 0], v2=[4, 1, 0] -> Chiqish: Kosinus: 0.98 -> Juda o'xshash
# ----------------------------------------------------------------------
# Yechimingizni shu yerga yozing:
# import math
# kirish_v1 = [5, 2, 0]
# kirish_v2 = [4, 1, 0]
# dot=sum(a * b for a, b in zip(kirish_v1, kirish_v2))
# norm_product = math.sqrt(sum(a ** 2 for a in kirish_v1)) * math.sqrt(sum(b ** 2 for b in kirish_v2))
# cosine_similarity = dot / norm_product if norm_product != 0 else 0
# if cosine_similarity > 0.8:
#     print(f"Kosinus: {cosine_similarity:.2f} -> Juda o'xshash")
# elif cosine_similarity > 0.4:
#     print(f"Kosinus: {cosine_similarity:.2f} -> O'rta o'xshash")
# else:
#     print(f"Kosinus: {cosine_similarity:.2f} -> Har xil")
