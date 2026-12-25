# ======================================================================
# 🎯 6-KUN | 1-bosqich: Dasturlash va Matematik Poydevor
# 📅 1-hafta: Python asoslari va Chiziqli Algebra | Sana: 2026-12-25
# ======================================================================
# 💻 1-QISM: Python (1.5 soat): Funksiyalar (def), parametrlar, return, lambda funksiyalar, List comprehension.
# 📐 2-QISM: Matematika (1 soat): Xos qiymatlar va xos vektorlar (Eigenvalues & Eigenvectors) — PCA algoritmi uchun asos.
# 📖 To'liq darslik va test: 6-darslik.html faylini brauzerda oching!
# ======================================================================


# ----------------------------------------------------------------------
# 📝 1-MASALA [Oson]: Tub sonlarni topuvchi funksiya
# Shart: Berilgan musbat n sonigacha bo'lgan barcha tub sonlarni qaytaruvchi funksiya yozing. Funksiya pozitsion argument qabul qilsin.
# Namuna: Kirish: 10 -> Chiqish: [2, 3, 5, 7]
# ----------------------------------------------------------------------
# Yechimingizni shu yerga yozing:
# def tub_sonlar(n):
#     tublar = []
#     for son in range(2, n + 1):
#         for i in range(2, int(son ** 0.5) + 1):
#             if son % i == 0:
#                 break
#         else:
#             tublar.append(son)
#     return tublar

# sonn=int(input("Musbat son kiriting: "))
# print(tub_sonlar(sonn))



# ----------------------------------------------------------------------
# 📝 2-MASALA [O'rta]: Matn statistikasi lambda bilan
# Shart: Berilgan jumladagi har bir so'zning uzunligini hisoblab, lug'at (dictionary) ko'rinishida qaytaruvchi funksiya tuzing. Bunda map yoki list comprehension ishlating.
# Namuna: Kirish: 'Artificial Intelligence is awesome' -> Chiqish: {'Artificial': 10, 'Intelligence': 12, 'is': 2, 'awesome': 7}
# ----------------------------------------------------------------------
# Yechimingizni shu yerga yozing:
def uzunliklar(jumla):
    return {s: len(s) for s in jumla.split()}

matn = input("Jumla kiriting: ")
print(uzunliklar(matn))


# ----------------------------------------------------------------------
# 📝 3-MASALA [O'rta]: Argumentlarni filtrlash va tartiblash
# Shart: Istalgan miqdordagi sonlarni (*args) qabul qilib, faqat juft sonlarni saralab, ularning kvadratini kamayish tartibida qaytaruvchi funksiya yozing.
# Namuna: Kirish: (1, 2, 3, 4, 5, 6) -> Chiqish: [36, 16, 4]
# ----------------------------------------------------------------------
# Yechimingizni shu yerga yozing:
# sonlar=list(map(int, input("Sonlarni kiriting (bo'sh joy bilan ajrating): ").split()))
# def juft_kvadrat(*args):
#     juft_sonlar = [son for son in args if son % 2 == 0]
#     kvadratlar = [son ** 2 for son in juft_sonlar]
#     return sorted(kvadratlar, reverse=True)
# print(juft_kvadrat(*sonlar))


# ----------------------------------------------------------------------
# 📝 4-MASALA [Matematika -> Kod]: 2x2 Matritsa Xos Qiymatlarini Noldan Topish
# Shart: NumPy ning tayyor .eig() funksiyasidan foydalanmasdan, 2x2 matritaning xarakteristik tenglamasini (determinant va kvadrat tenglama ildizlarini) topuvchi funksiya yozing.
# Namuna: Kirish: [[2, 1], [1, 2]] -> Chiqish: [3.0, 1.0]
# ----------------------------------------------------------------------
# Yechimingizni shu yerga yozing:



# ----------------------------------------------------------------------
# 📝 5-MASALA [Mini-Challenge]: Soddalashtirilgan PCA Qadamlari
# Shart: Berilgan 2D ma'lumotlar matritsasini markazlashtirib, kovariatsiya matrizasini toping va eng katta xos qiymatga ega xos vektorni aniqlab, ma'lumotlarni o'sha o'qqa proyeksiyalang.
# Namuna: Kirish: [[1, 2], [3, 4], [5, 6]] -> Chiqish: 1D proyeksiyalangan massiv
# ----------------------------------------------------------------------
# Yechimingizni shu yerga yozing:


