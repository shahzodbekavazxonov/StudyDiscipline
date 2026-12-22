# ======================================================================
# 🎯 4-KUN | 1-bosqich: Dasturlash va Matematik Poydevor
# 📅 1-hafta: Python asoslari va Chiziqli Algebra | Sana: 2026-12-16
# ======================================================================
# 💻 1-QISM: Python (1.5 soat): Ma'lumot tuzilmalari (1-qism): List va Tuple, indekslash va kesish (slicing).
# 📐 2-QISM: Matematika (1 soat): Matritsalarni ko'paytirish qoidalari (Matrix multiplication) — neyron tarmoqlarning asosi.
# 📖 To'liq darslik va test: 4-darslik.html faylini brauzerda oching!
# ======================================================================


# ----------------------------------------------------------------------
# 📝 1-MASALA [Oson]: Ro'yxatni o'rtasidan bo'lish
# Shart: Berilgan istalgan uzunlikdagi sonlar ro'yxatining birinchi yarmigacha bo'lgan qismini slicing yordamida ajratib oling va chop eting.
# Namuna: Kirish: [10, 20, 30, 40, 50, 60] -> Chiqish: [10, 20, 30]
# ----------------------------------------------------------------------
# Yechimingizni shu yerga yozing:

# sonlar=int(input("Son kiriting"))
# sonlarrr=[]
# for x in range(sonlar):
#     raqam=int(input("Raqam:"))
#     sonlarrr.append(raqam)
# print(sonlarrr[0:int(len(sonlarrr)/2)])

# ----------------------------------------------------------------------
# 📝 2-MASALA [O'rta]: Juft indeksdagi elementlarni yig'indisi
# Shart: Berilgan list ichidagi juft indeksda joylashgan elementlarni slicing qadam (step) parametri yordamida tanlab olib, ularning yig'indisini hisoblang.
# Namuna: Kirish: [5, 10, 15, 20, 25] -> Chiqish: 45 (5 + 15 + 25)
# ----------------------------------------------------------------------
# Yechimingizni shu yerga yozing:
# sonlar=int(input("Son kiriting"))
# sonlarrr=[]
# son=0
# for x in range(sonlar):
#     raqam = int(input("Raqam:"))
#     sonlarrr.append(raqam)
# index_juft=sonlarrr[0::2]
# for x in index_juft:
#     son+=x
# print(son)




# ----------------------------------------------------------------------
# 📝 3-MASALA [O'rta]: Tuple ichidan element qidirish va sanash
# Shart: Berilgan tuple ichida ma'lum bir element necha marta takrorlanishini aniqlang va uning birinchi uchragan indeksini toping.
# Namuna: Kirish: tuple=(1, 2, 3, 2, 4, 2), qiymat=2 -> Chiqish: Soni: 3, Indeksi: 1
# ----------------------------------------------------------------------
# Yechimingizni shu yerga yozing:
# sonlar=(1, 2, 3, 2, 4, 2)
# son_top=int(input("Qaysi sonni sanashni xohlaysiz:"))
# if son_top in sonlar:
#     count = sonlar.count(son_top)
#     index = sonlar.index(son_top)
#     print(f"Soni: {count}, Indeksi: {index}")


# ----------------------------------------------------------------------
# 📝 4-MASALA [Matematika -> Kod]: Vektorlar skalyar ko'paytmasi (Dot Product)
# Shart: Bir xil o'lchamdagi ikkita bir o'lchamli list (vektor) berilgan. Ularning mos elementlarini ko'paytirib, yig'indisini (skalyar ko'paytmani) noldan tsikl yordamida hisoblang.
# Namuna: Kirish: v1 = [1, 2, 3], v2 = [4, 5, 6] -> Chiqish: 32 (1*4 + 2*5 + 3*6)
# ----------------------------------------------------------------------
# Yechimingizni shu yerga yozing:

# v1 = [1, 2, 3]
# v2 = [4, 5, 6]
# yigindi = 0
# for i in range(len(v1)):
#     yigindi += v1[i] * v2[i]
# print(yigindi)

# ----------------------------------------------------------------------
# 📝 5-MASALA [Mini-Challenge]: Turli o'lchamli matritsa ko'paytmasi sharti tekshiruvi
# Shart: Ikkita matritsa berilganda, ularning o'lchamlari ko'paytirish uchun mos kelishini (birinchining ustunlar soni ikkinchining qatorlar soniga tengligini) tekshiruvchi dastur yozing.
# Namuna: Kirish: A (2x3), B (3x2) -> Chiqish: True (Ko'paytirib bo'ladi)
# ----------------------------------------------------------------------
# Yechimingizni shu yerga yozing:

# bir_matritsa = [[1, 2, 3], [4, 5, 6]]  # 2x3 matritsa
# ikki_matritsa = [[7, 8], [9, 10], [11, 12]]  # 3x2 matritsa
# if len(bir_matritsa[0]) == len(ikki_matritsa):
#     print(True)
# else:
#     print(False)
