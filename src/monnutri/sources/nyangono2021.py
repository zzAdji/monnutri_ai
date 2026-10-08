"""Nyangono Biyegue C.F. et al. (2021). Macronutrient Values of Local Meals of Some Cameroonian Traditional Communities Living in
Yaounde. Journal of Food and Nutrition Sciences 9(2): 57-63. doi:10.11648/j.jfns.20210902.14   [Fichier source : articlefed8.pdf]

TRANSCRIPTION fidèle des tableaux 1-4 (description des plats) et 5-8 (composition). 41 plats préparés au laboratoire, 3 répétitions.
Valeurs : MS = matière sèche (% du produit frais) ; cendres, protéines, lipides en g/100 g de MATIÈRE SÈCHE ; humidité en g/100 g de produit frais.
Aucune valeur de glucides, sodium, sucres, fibres ou énergie dans l'étude.
Colonnes : (id, communauté, région, nom, code, féculent, forme, ingrédients, MS, cendres, protéines, lipides, humidité)
"""
W, C, L, A = "Ouest", "Centre", "Littoral", "Adamaoua"
ROWS = [
 # Bamougoum (tableaux 1 et 5)
 ("N-B1", "Bamougoum", W, "Sauce jaune (péna'atchu) / taro pilé", "TSJ", "taro pilé", "sauce légère", ["huile de palme", "épices", "poisson sec", "piment", "sel", "macabo/taro"], 27.06, 3.94, 8.66, 83.47, 72.94),
 ("N-B2", "Bamougoum", W, "Sauce jaune et gombo / fufu de maïs (messanna'atchuregan)", "CSJ", "fufu de maïs", "sauce légère", ["huile de palme", "épices", "poisson sec", "piment", "sel", "gombo"], 22.40, 2.35, 5.49, 91.37, 77.60),
 ("N-B3", "Bamougoum", W, "Sauce jaune et herbe à éléphant / fufu de maïs (messanna'atchusisson)", "CSSL", "fufu de maïs", "sauce légère", ["huile de palme", "épices", "piment", "sel", "herbe à éléphant (Pennisetum)"], 15.74, 2.10, 0.94, 93.86, 84.26),
 ("N-B4", "Bamougoum", W, "Maïs sec pelé et feuilles de morelle (tchou'ouguessandjap)", "PML", "maïs sec pelé", "pâte", ["feuilles de morelle noire", "huile de palme", "sel", "piment"], 45.43, 2.01, 3.70, 89.68, 54.57),
 ("N-B5", "Bamougoum", W, "Sauce noire et gombo / fufu de maïs (messanna'atchè'e)", "CSN", "fufu de maïs", "sauce légère", ["gombo", "épices", "sel", "piment"], 19.55, 1.83, 5.81, 88.29, 80.45),
 ("N-B6", "Bamougoum", W, "Sauce jaune et aubergines / taro pilé (na'atchuchèchouo)", "TSJA", "taro pilé", "sauce légère", ["huile de palme", "épices", "aubergines", "piment", "sel"], 12.36, 2.06, 1.81, 85.23, 87.64),
 ("N-B7", "Bamougoum", W, "Ragoût de banane (kentiè tam)", "BM", "banane non mûre", "morceaux", ["banane", "arachide", "huile de palme", "poisson sec", "piment"], 26.73, 2.21, 2.06, 47.76, 73.27),
 # Dschang (tableaux 1 et 5)
 ("N-D1", "Dschang", W, "Arachide fraîche aux feuilles de morelle / banane (Mebou'oh)", "MALB", "banane non mûre", "pâte", ["feuilles de morelle noire", "arachide fraîche", "sel"], 27.61, 2.00, 3.88, 47.17, 73.40),
 ("N-D2", "Dschang", W, "Pommes de terre écrasées et ignames séchées (Nguin)", "PPIS", "pomme de terre / igname séchée", "pâte", ["pomme de terre", "igname séchée", "huile de palme"], 32.00, 2.48, 2.41, 46.40, 68.00),
 ("N-D3", "Dschang", W, "Sauce jaune aux feuilles de sissongo / taro (Apa'ahchouchoun)", "TSJS", "taro", "sauce épaisse", ["feuilles de sissongo", "natron (potasse)", "poisson sec", "huile de palme", "épices"], 28.40, 2.44, 8.46, 47.90, 71.60),
 ("N-D4", "Dschang", W, "Ragoût d'igname", "IM", "igname", "morceaux", ["igname", "huile de palme", "poisson sec", "ail", "oignon", "Ricinodendron"], 26.80, 2.38, 1.86, 26.90, 73.21),
 ("N-D5", "Dschang", W, "Taro pilé aux légumes rôtis (Kwa-ndzap)", "MPLS", "taro pilé", "pâte", ["macabo", "feuilles de morelle noire", "oignon", "tomate", "sel", "huile de palme"], 30.58, 2.72, 1.30, 53.51, 69.42),
 ("N-D6", "Dschang", W, "Gâteau de banane aux feuilles de piment (Menda'ah)", "GBFP", "banane", "pâte", ["banane", "feuilles de piment", "sel", "huile de palme"], 35.55, 2.87, 2.72, 53.72, 64.45),
 # Bafia (tableaux 2 et 6)
 ("N-F1", "Bafia", C, "Sauce de jeunes cabosses de cacao / fufu de maïs (kakaeadaeukepenkibazi)", "CCM", "fufu de maïs", "sauce épaisse", ["jeunes cabosses de cacao", "poisson sec", "écrevisses sèches", "huile de palme", "piment", "oignon", "tomate", "sel"], 22.40, 2.46, 34.26, 84.46, 77.60),
 ("N-F2", "Bafia", C, "Melon aux aubergines (mereingdaeuteréé)", "MA", "melon (egusi)", "sauce épaisse", ["graines de melon", "aubergines", "sel", "huile de palme", "poisson sec", "oignon", "piment", "écrevisses sèches"], 15.67, 1.36, 24.94, 90.85, 84.33),
 ("N-F3", "Bafia", C, "Jeunes feuilles de palmier / fufu de maïs (ndoongdaeukepenkibazi)", "PCM", "fufu de maïs", "sauce épaisse", ["jeunes feuilles de palmier", "poisson sec", "piment", "sel", "huile de palme", "oignon"], 21.13, 1.83, 42.52, 87.73, 78.87),
 ("N-F4", "Bafia", C, "Jeunes feuilles de sissongo / fufu de maïs (mechongchongdaeukepenkibazi)", "SCM", "fufu de maïs", "sauce épaisse", ["jeunes feuilles de sissongo", "écrevisses sèches", "huile de palme", "poisson sec", "sel", "piment", "egusi"], 23.16, 1.08, 50.48, 43.39, 76.84),
 ("N-F5", "Bafia", C, "Feuilles de morelle / fufu de maïs (Bitossodaeukepenkibazi)", "BCM", "fufu de maïs", "sauce épaisse", ["feuilles de morelle noire", "piment", "sel", "huile de palme"], 2.23, 2.72, 19.71, 88.02, 97.77),
 ("N-F6", "Bafia", C, "Chenilles grillées / tubercules de manioc (gououdaeukidjanekibeudoun)", "CTM", "tubercules de manioc", "morceaux", ["chenilles", "sel", "oignon", "piment", "huile de palme"], 49.49, 1.93, 53.53, 63.41, 50.51),
 # Eton (tableaux 2 et 6)
 ("N-E1", "Eton", C, "Feuilles de melon / tubercules de manioc (Midjen)", "FMM", "tubercules de manioc", "sauce épaisse", ["feuilles de melon", "pulpe de noix de palme", "arachides"], 6.39, 1.13, 0.33, 73.97, 99.61),
 ("N-E2", "Eton", C, "Feuilles de Paï / tubercules de manioc (Paï)", "PM", "tubercules de manioc", "sauce épaisse", ["feuilles de Paï", "sel", "arachide", "huile de palme"], 32.21, 1.87, 0.46, 70.86, 67.79),
 ("N-E3", "Eton", C, "Plats de termites / bâton de manioc (nkongi-sil)", "MTBM", "bâton de manioc", "pâte", ["termites écrasées", "sel", "piment", "épices locales"], 45.53, 2.89, 11.06, 75.60, 54.47),
 ("N-E4", "Eton", C, "Feuilles de saka'a / tubercules de manioc", "SM", "tubercules de manioc", "sauce épaisse", ["feuilles de saka'a", "arachides", "huile de palme"], 35.31, 4.16, 10.20, 82.74, 64.69),
 ("N-E5", "Eton", C, "Jeunes pousses de sissongo / tubercules de manioc (Misson)", "JPSM", "tubercules de manioc", "sauce épaisse", ["jeunes pousses de sissongo", "pulpe de noix de palme", "piment", "sel", "poisson sec", "oignon", "tomate", "épices locales"], 15.58, 2.43, 8.38, 71.72, 84.42),
 ("N-E6", "Eton", C, "Purée d'aubergines (Ipirikzon)", "PAM", "tubercules de manioc", "purée", ["aubergines", "arachide", "oignon", "sel", "huile de palme"], 30.70, 2.71, 9.13, 76.41, 69.30),
 # Mbo (tableaux 3 et 7)
 ("N-M1", "Mbo", L, "Koki de patate douce (Ekokialang)", "KP", "patate douce", "pâte", ["patate douce", "feuilles de macabo", "huile de palme", "sel", "piment", "eau"], 32.51, 1.37, 1.40, 65.43, 67.49),
 ("N-M2", "Mbo", L, "Koki de maïs sec (Ekokimbè)", "KMS", "maïs", "pâte", ["maïs sec", "feuilles de macabo", "huile de palme", "sel", "piment", "eau"], 23.59, 1.49, 2.48, 62.47, 76.41),
 ("N-M3", "Mbo", L, "Koki de plantain sec (Ekokimpouh)", "KPS", "plantain", "pâte", ["farine de plantain séché", "feuilles de macabo", "huile de palme", "sel", "piment", "eau"], 33.48, 0.94, 0.77, 63.77, 66.52),
 ("N-M4", "Mbo", L, "Koki de niébé (Ekokikeun)", "KN", "feuilles de macabo", "pâte", ["pois bambara (vouandzou)", "huile de palme", "feuilles de macabo", "sel", "piment", "eau"], 26.60, 0.86, 1.90, 67.25, 73.40),
 ("N-M5", "Mbo", L, "Koki de maïs frais (Ekokietoumbè)", "KMF", "maïs", "pâte", ["maïs frais", "feuilles de macabo", "huile de palme", "sel", "piment", "eau"], 23.56, 0.78, 2.78, 75.01, 76.44),
 ("N-M6", "Mbo", L, "Koki de macabo (Ekokialang)", "KMA", "macabo", "pâte", ["macabo", "feuilles de macabo", "huile de palme", "sel", "piment", "eau", "poisson sec"], 27.70, 1.25, 0.00, 70.32, 72.30),
 ("N-M7", "Mbo", L, "Soupe verte (Essouba) / taro pilé", "TPSV", "taro pilé", "sauce épaisse", ["taro", "sel", "piment", "jeunes feuilles de taro", "huile de palme", "eau", "poisson sec"], 23.47, 1.26, 0.79, 66.49, 76.53),
 # Haoussa (tableaux 4 et 8)
 ("N-H1", "Haoussa", A, "Soupe de baobab, bœuf / fufu de riz (touhonchincapa/kouka)", "CRSB", "fufu de riz", "soupe épaisse", ["poudre de feuilles de baobab", "ail", "oignon", "huile d'arachide", "sel", "tomate", "viande de bœuf"], 16.29, 0.59, 0.49, 80.82, 83.71),
 ("N-H2", "Haoussa", A, "Gombo frais, bœuf / fufu de manioc (touhongourka/coubewa)", "CMGF", "fufu de manioc", "soupe épaisse", ["gombo", "ail", "oignon", "huile d'arachide", "sel", "tomate", "viande de bœuf"], 21.52, 0.49, 2.90, 56.57, 78.48),
 ("N-H3", "Haoussa", A, "Soye / fufu de manioc (touhongourkasoye)", "CMSO", "fufu de manioc", "soupe épaisse", ["tomates", "ail", "oignon", "huile d'arachide", "sel", "gingembre", "eau", "viande de bœuf"], 28.41, 0.94, 0.54, 54.48, 71.59),
 ("N-H4", "Haoussa", A, "Folere (oseille), bœuf / fufu de riz (touhonchincapa/yakouwa)", "CRFO", "fufu de riz", "soupe épaisse", ["folere (Hibiscus sabdariffa)", "ail", "oignon", "tomate", "arachide pilée", "huile d'arachide", "sel", "viande de bœuf"], 18.60, 0.44, 0.51, 50.98, 81.40),
 ("N-H5", "Haoussa", A, "Soupe de baobab, bœuf / fufu de maïs (touhon mascara/kouka)", "CMAIBA", "fufu de maïs", "soupe épaisse", ["poudre de feuilles de baobab", "tomate", "ail", "oignon", "huile d'arachide", "sel", "viande de bœuf"], 18.77, 0.29, 2.95, 53.08, 81.23),
 ("N-H6", "Haoussa", A, "Lalo séché, bœuf / fufu de maïs (touhon mascara/laloboucheche)", "CMAILS", "fufu de maïs", "soupe épaisse", ["poudre de feuilles de lalo (corète)", "ail", "oignon", "tomate", "huile d'arachide", "sel", "viande de bœuf"], 17.61, 0.48, 2.67, 51.49, 82.39),
 ("N-H7", "Haoussa", A, "Lalo frais, bœuf / fufu de riz (Touhonchincapa/lalo)", "CRLF", "fufu de riz", "soupe épaisse", ["feuilles fraîches de lalo (corète)", "ail", "tomate", "oignon", "huile d'arachide", "sel", "viande de bœuf"], 13.90, 0.62, 1.98, 50.21, 86.10),
 ("N-H8", "Haoussa", A, "Lalo séché, bœuf / fufu de riz (touhonchincapa/laloboucheche)", "CRLS", "fufu de riz", "soupe épaisse", ["poudre de feuilles de lalo (corète)", "ail", "oignon", "tomate", "huile d'arachide", "sel", "viande de bœuf"], 17.20, 0.40, 1.88, 61.33, 82.80),
 ("N-H9", "Haoussa", A, "Gombo séché, bœuf / fufu de maïs (touhon mascara/coubewaboucheche)", "CMAIGS", "fufu de maïs", "soupe épaisse", ["poudre de gombo", "ail", "oignon", "huile d'arachide", "tomate", "sel", "viande de bœuf"], 19.14, 0.19, 2.08, 60.29, 80.86),
]
