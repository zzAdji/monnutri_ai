"""Kombou M.N. & Joseph A. (1984). Composition protéique et minérale de quelques plats traditionnellement cuisinés en milieu urbain
(Yaoundé). Revue Science et Technique (Sci. Santé) 1(1-2): 31-44.  [Fichier source : 20456.pdf, pages 31-44 de la revue]

TRANSCRIPTION fidèle des tableaux 1, 2 et 3 (valeurs POUR 100 g DE MATIÈRE SÈCHE, sauf M.S. en % du produit frais).
Colonnes : (id, groupe, nom, n_échantillons, ms_pct, proteines_g_ms, cendres_g_ms, P, Ca, Mg, Fe [mg % M.S.], flags)
flags : "?" = valeur illisible/suspecte (voir note). Aucune valeur de lipides, glucides, sodium ou énergie dans cette étude.
"""

T1 = "Groupe I : plats à base d'aliments de base (tableau 1)"
T2 = "Groupe II : sauces « liquides » (tableau 2)"
T3 = "Groupe III : sauces à base de feuilles et légumes (tableau 3)"

ROWS = [
 # ---- Tableau 1 (p.33-34) ----
 ("K1-01", T1, "Bouillie de maïs", 1, 56.3, 7.6, 0.4, 64.3, 2.5, 29.1, 11.2, ()),
 ("K1-02", T1, "Couscous de maïs", 5, 20.1, 9.0, 1.5, 258.2, 12.4, 102.0, 7.5, ()),
 ("K1-03", T1, "Couscous de farine de maïs et manioc", 2, 27.6, 7.6, 1.4, 267.8, 1.4, 123.2, 6.5, ()),
 ("K1-04", T1, "Maïs frais aux feuilles de manioc", 2, 22.1, 10.0, 2.3, 270.1, 65.6, 106.3, 5.0, ()),
 ("K1-05", T1, "Maïs frais aux haricots rouges", 2, 35.9, 18.4, 4.5, 350.4, 73.0, 97.0, 6.7, ()),
 ("K1-06", T1, "Pâte de maïs", 1, 35.8, 10.3, 2.2, 310.1, 17.6, 71.2, 9.5, ()),
 ("K1-07", T1, "Taro pilé", 1, 33.5, 5.7, 4.2, 216.1, 126.3, 114.6, 7.2, ()),
 ("K1-08", T1, "Macabo (tubercule cuit à l'eau)", 3, 35.7, 6.2, 3.4, 130.0, 16.8, 61.9, 4.8, ()),
 ("K1-09", T1, "Macabo pilé", 1, 33.9, 5.0, 3.8, 132.4, 26.5, 75.2, 2.9, ()),
 ("K1-10", T1, "Macabo préparé avec les feuilles de manioc", 1, 32.3, 5.0, 2.8, 149.5, 27.9, 60.4, 6.8, ()),
 ("K1-11", T1, "Igname dumetorum (tubercule cuit à l'eau)", 1, 17.3, 8.1, 2.9, 148.0, 50.3, 83.8, 5.8, ()),
 ("K1-12", T1, "Bâton de manioc", 2, 45.5, 0.9, 1.1, 61.1, 24.4, 29.9, 3.7, ()),
 ("K1-13", T1, "Boule de manioc (foufou)", 5, 27.4, 1.5, 1.5, 113.5, 39.8, 55.1, 13.5, ()),
 ("K1-14", T1, "Couscous de tapioca (gari)", 1, 26.0, 0.8, 1.9, 37.7, 44.6, 45.0, 5.4, ()),
 ("K1-15", T1, "Manioc en cossettes", 1, 29.9, 1.0, 1.3, 50.8, 26.8, 34.1, 2.0, ()),
 ("K1-16", T1, "Manioc (racine cuite à l'eau)", 3, 39.6, 1.8, 2.0, 85.4, 27.3, 48.2, 1.5, ()),
 ("K1-17", T1, "Pomme de terre (tubercule cuit à l'eau)", 1, 23.1, 10.8, 7.8, 261.0, 38.1, 117.3, 4.8, ()),
 ("K1-18", T1, "Pâte de pomme de terre", 1, 28.1, 7.5, 5.7, 134.5, 15.7, 90.7, 5.3, ()),
 ("K1-19", T1, "Pâte de pomme de terre pilée et fourrée aux haricots noirs", 1, 33.1, 16.3, 4.8, 318.7, 45.0, 122.7, 6.9, ()),
 ("K1-20", T1, "Pâte de pomme de terre pilée et fourrée aux haricots rouges", 1, 29.3, 16.7, 3.8, 302.0, 79.9, 63.1, 4.8, ()),
 ("K1-21", T1, "Pâte de pomme de terre pilée et fourrée aux feuilles de courge", 1, 22.3, 12.1, 4.0, 243.9, 207.6, 76.7, 9.4, ()),
 ("K1-22", T1, "Plantain mûr bouilli", 1, 34.4, 3.8, 3.8, 68.9, 14.2, 80.8, 4.4, ()),
 ("K1-23", T1, "Plantain non mûr bouilli", 1, 34.5, 8.4, 2.3, 83.2, 14.2, 90.4, 1.4, ()),
 ("K1-24", T1, "Plantain frit dans l'huile de palme", 1, 62.3, 3.5, 1.9, 58.1, 6.1, 66.6, 3.7, ()),
 ("K1-25", T1, "Plantain cuit et mélangé dans l'huile de palme", 1, 30.2, 2.3, 3.3, 59.3, 9.3, 106.6, 2.3, ()),
 ("K1-26", T1, "'Akwan' : macabo râpé cuit à l'étouffée dans les feuilles de bananier", 3, 23.7, 5.1, 4.6, 144.7, 25.3, 70.9, 9.3, ("protéines illisibles : 5,1 ou 5,7",)),
 ("K1-27", T1, "Ragoût de macabo", 2, 30.0, 6.7, 4.3, 139.7, 36.3, 79.0, 3.3, ()),
 ("K1-28", T1, "Pâte de macabo pilée et fourrée aux haricots rouges", 1, 40.2, 11.2, 5.0, 200.7, 69.4, 82.6, 5.0, ()),
 ("K1-29", T1, "Patate douce (tubercule cuit à l'eau)", 1, 28.2, 4.3, 3.9, 363.1, 74.8, 76.6, 2.8, ()),
 ("K1-30", T1, "Pâte de plantain pilé et fourré aux haricots rouges", 1, 45.8, 8.3, 3.1, 144.1, 40.4, 92.8, 7.2, ()),
 ("K1-31", T1, "Ragoût de plantain au poisson sec (hareng)", 2, 27.7, 9.4, 5.4, 177.3, 108.3, 85.2, 19.5, ()),
 ("K1-32", T1, "Ragoût de plantain à la viande de bœuf", 2, 29.6, 4.1, 6.1, 114.5, 66.6, 94.6, 4.1, ()),
 ("K1-33", T1, "Safoutier : fruit (pulpe)", 1, 68.1, 7.1, 1.3, 87.1, 75.5, 130.1, 3.7, ()),
 # ---- Tableau 2 (p.35-36) ----
 ("K2-01", T2, "Sauce d'arachide avec tomates (ou noyaux de mangue sauvage) et poisson frais (bar)", 2, 18.4, 20.1, 11.9, 342.4, 57.0, 103.2, 10.8, ()),
 ("K2-02", T2, "Sauce d'arachide avec tomates, avec ou sans gombos, et viande de bœuf", 4, 21.0, 24.3, 8.6, 417.1, 68.1, 101.9, 7.1, ()),
 ("K2-03", T2, "Sauce d'arachide avec tomates, avec ou sans gombos, et poisson sec (hareng)", 5, 19.0, 21.6, 11.0, 427.9, 160.0, 139.5, 11.0, ()),
 ("K2-04", T2, "Sauce d'arachide avec tomates et viande de poulet", 1, 25.6, 6.2, 21.1, 351.5, 93.3, 116.4, 14.4, ("protéines 6,2 et cendres 21,1 : cendres implausibles, inversion probable dans la source",)),
 ("K2-05", T2, "Pâte d'arachide", 1, 53.3, 30.0, 4.9, 414.8, 79.0, 226.8, 8.4, ()),
 ("K2-06", T2, "Caramel (arachides cuites enrobées de sucre)", 1, 94.4, 10.0, 1.4, 264.9, 32.4, 123.3, 3.7, ()),
 ("K2-07", T2, "Gâteau de haricot dolique « Koki »", 4, 35.1, 15.1, 5.7, 256.7, 38.4, 96.0, 8.5, ()),
 ("K2-08", T2, "Haricot rouge frit avec tomate dans l'huile de palme", 3, 37.3, 16.3, 4.8, 282.3, 82.0, 87.4, 7.0, ()),
 ("K2-09", T2, "Sauce graines de courge, avec tomates et poisson frais (maquereau)", 2, 16.3, 30.7, 12.9, 899.0, 164.4, 335.6, 27.6, ()),
 ("K2-10", T2, "Sauce graines de courge et d'arachide avec tomates, gombos, crevettes et poisson (maquereau)", 1, 14.1, 24.8, 14.2, 1094.3, 863.1, 241.8, 13.5, ()),
 ("K2-11", T2, "Sauce graines de courge avec tomates, avec ou sans gombos, et poisson sec (hareng)", 3, 11.3, 39.8, 13.3, 731.8, 115.9, 248.7, 15.0, ()),
 ("K2-12", T2, "Sauce graines de courge avec tomates et poisson frais (bar)", 2, 17.9, 27.9, 11.2, 758.6, 332.9, 232.9, 13.9, ()),
 ("K2-13", T2, "Sauce graines de courge avec ou sans crevettes et viande de bœuf", 2, 15.0, 21.3, 14.0, 572.0, 220.6, 216.0, 16.6, ()),
 ("K2-14", T2, "Gâteau de graines de courge aux œufs et viande de bœuf", 1, 36.6, 47.0, 7.7, 876.5, 65.9, 366.6, 14.5, ()),
 ("K2-15", T2, "Gâteau de graines de courge au poisson frais (bar)", 1, 36.3, 38.3, 10.7, 973.3, 597.8, 286.8, 12.4, ()),
 ("K2-16", T2, "Sauce graines de Ricinodendron au poisson frais (maquereau)", 1, 77.9, 17.1, 2.1, 98.7, 56.5, 33.0, 1.4, ()),
 ("K2-17", T2, "Sauce amandes de mangue sauvage avec tomates", 1, 17.0, 10.6, 12.9, 204.1, 102.4, 107.1, 11.8, ()),
 ("K2-18", T2, "Sauce amandes de mangue sauvage et graines de Ricinodendron", 1, 17.1, 13.5, 8.8, 454.4, 163.2, 174.9, 7.6, ()),
 ("K2-19", T2, "Sauce jaune (« Nya Pan ») riche en huile de palme", 2, 15.0, 4.7, 14.0, 221.3, 89.3, 60.7, 18.7, ()),
 ("K2-20", T2, "Jus de noix de palme avec tomates fraîches et poisson sec (hareng)", 1, 12.8, 10.9, 12.5, 406.3, 188.3, 143.8, 14.1, ()),
 ("K2-21", T2, "Sauce gluante aux écorces de Triumfetta pentandra (« Nkui »)", 2, 3.7, 5.4, 48.7, 140.5, 356.8, 216.2, 91.8, ("cendres 48,7 g % M.S. et fer 91,8 : valeurs atypiques à vérifier",)),
 # ---- Tableau 3 (p.37-39) ----
 ("K3-01", T3, "Sauce feuilles d'amaranthe avec maquereau en conserve (« folong »)", 1, 28.1, 14.2, 6.4, 398.9, 299.3, 105.7, 7.5, ()),
 ("K3-02", T3, "Sauce « folong » à la viande de bœuf", 1, 26.7, 8.6, 8.2, 378.3, 195.1, 192.1, 40.5, ()),
 ("K3-03", T3, "Sauce « folong » au poisson sec (hareng)", 1, 25.4, 23.6, 8.7, 627.6, 651.6, 265.0, 17.3, ()),
 ("K3-04", T3, "Sauce feuilles de « Ndolé » (Vernonia amygdalina)", 1, 20.9, 22.0, 11.5, 437.8, 347.9, 143.1, None, ("fer non renseigné (—)",)),
 ("K3-05", T3, "Sauce feuilles de courge et arachide", 1, 17.5, 18.3, 9.7, 380.0, 324.6, 194.3, 29.1, ()),
 ("K3-06", T3, "Sauce feuilles de manioc (« Kpem »)", 2, 29.7, 8.1, 2.0, 107.1, 92.9, 80.1, 5.1, ()),
 ("K3-07", T3, "Sauce d'« Okok » (Gnetum buchholzianum) et arachide et poisson sec (hareng)", 2, 27.0, 15.6, 5.6, 319.3, 211.1, 142.2, 19.3, ()),
 ("K3-08", T3, "Sauce feuilles de dolique avec tomate et arachide", 1, 24.3, 18.1, 11.9, 235.8, 271.6, 210.7, 32.9, ()),
 ("K3-09", T3, "Sauce morelle noire (« Osan Zom »)", 2, 30.5, 16.4, 5.6, 149.5, 372.1, 135.4, 27.5, ()),
 ("K3-10", T3, "Sauce feuilles de « Zom » (Solanum nodiflorum)", 1, 19.9, 8.0, 3.5, 98.5, 314.1, 211.1, 4.0, ()),
 ("K3-11", T3, "Sauce corète potagère et graines de courge et poisson sec (hareng)", 1, 16.9, 25.4, 12.4, 490.5, 370.4, 178.7, 15.4, ()),
 ("K3-12", T3, "Sauce corète potagère et arachide et poisson sec (hareng)", 2, 28.4, 28.9, 8.1, 506.0, 298.2, 121.1, 17.3, ()),
 ("K3-13", T3, "Sauce gombo avec tomates fraîches et poisson sec (hareng)", 2, 12.3, 33.3, 15.5, 540.7, 474.8, 138.2, 26.0, ()),
 ("K3-14", T3, "Sauce gombo avec tomates fraîches, graines de courge et poisson sec (hareng)", 1, 16.9, 24.9, 8.3, 423.7, 139.7, 140.2, 40.2, ()),
 ("K3-15", T3, "Tomates fraîches frites dans l'huile de palme avec viande de poulet", 1, 71.9, 12.2, 3.9, 247.6, 66.1, 36.9, 13.6, ()),
 ("K3-16", T3, "Sauce tomate fraîche avec choux et viande de bœuf", 1, 30.7, 9.5, 8.1, 564.8, 333.9, 61.9, 61.2, ()),
 ("K3-17", T3, "Sauce tomate fraîche avec carottes et viande de porc", 1, 27.5, 5.5, 8.0, 165.8, 17.5, 44.0, 7.3, ()),
 ("K3-18", T3, "Sauce tomate fraîche avec graines de Ricinodendron et poisson frais (maquereau)", 1, 24.8, 14.1, 12.1, 606.5, 270.6, 279.8, 21.4, ()),
 ("K3-19", T3, "« Mbongô Tjobi » : sauce tomate, écorces d'arbre à ail, maniguette et poisson frit (maquereau)", 1, 40.4, 20.8, 6.2, 506.9, 298.0, 91.1, 11.1, ()),
 ("K3-20", T3, "« Mbongô Tjobi » : sauce tomate, graines de Ricinodendron, maniguette, écorces d'arbre à ail et poisson frais (maquereau)", 1, 46.3, 11.0, 7.3, 283.8, 178.2, 85.9, 14.0, ()),
]

# Apports journaliers MOYENS chez des ENFANTS de 6 à 10 ans (tableaux 4 et 5) : (aliment, quantité g/jour, n, repas relevé ou None)
# À NE PAS utiliser comme portion d'adulte.
INTAKES_CHILDREN_6_10 = [
 ("Plantain bouilli", 390.0, 6, None), ("Macabo bouilli", 432.0, 8, None), ("Taro pilé", 512.5, 2, "déjeuner"),
 ("Manioc bouilli", 396.5, 3, None), ("Igname bouillie", 210.2, 4, "dîner"), ("Couscous de maïs", 788.2, 3, None),
 ("Couscous de manioc", 545.0, 2, None), ("Macabo râpé", 317.5, 6, "déjeuner"),
 ("Sauce « keleng-keleng » (corète potagère)", 346.7, 3, None), ("Légume « zom »", 382.5, 2, None), ("Légume « okok »", 352.5, 2, None),
 ("Légume « folong » (feuilles d'amaranthe)", 252.6, 5, None), ("Légume aux feuilles de haricots doliques", 250.0, 1, None),
 ("Sauce graines de courge", 155.0, 1, None), ("Sauce arachide", 299.8, 4, None), ("Sauce jaune", 197.5, 2, "déjeuner"),
 ("« Mbongô Tjobi » (sauce à l'écorce d'arbre à ail)", 83.7, 2, None), ("Pâte d'arachide", 78.3, 3, "dîner"), ("« Kpem » (feuilles de manioc)", 230.0, 3, "déjeuner"),
]
