# key|French|English|Arabic
_T = """IN|Arrivé|Came in|دخلت سلعة
OUT|Sorti|Took out|خرجت سلعة
new|Nouveau produit|New product|منتج جديد
edit|Corriger|Fix|تصحيح
undo|Annuler la dernière|Undo last|إلغاء آخر عملية
hist|Historique|History|السجل
pdf|Liste PDF|List PDF|قائمة PDF
backup|Copie USB|USB copy|نسخة على USB
search|Chercher un produit|Find a product|ابحثي عن منتج
all|Tout|All|الكل
buy|À acheter|To buy|يجب شراؤها
name|Produit|Product|المنتج
cat|Catégorie|Category|الفئة
qty|Quantité|Quantity|الكمية
unit|Unité|Unit|الوحدة
min|Prévenir quand il reste|Warn me when left|نبهيني عندما يبقى
status|État|Status|الحالة
ok|Bien|Fine|كافٍ
low|Bientôt fini|Running low|قليل
out|Fini|Finished|نفد
remove|Supprimer ce produit|Remove this product|حذف هذا المنتج
date|Date|Date|التاريخ
change|Changement|Change|التغيير
done|Terminé |Done |تم 
select|Cliquez d'abord sur un produit.|Click a product first.|اضغطي على المنتج أولاً.
nothing|Rien à annuler.|Nothing to undo.|لا يوجد ما يمكن إلغاؤه.
bad_qty|Écrivez une quantité plus grande que zéro.|Enter a quantity above zero.|اكتبي كمية أكبر من صفر.
not_enough|Il n'y en a pas assez en stock.|There is not enough in stock.|الكمية غير كافية في المخزن.
bad_name|Écrivez le nom.|Enter the name.|اكتبي اسم المنتج.
duplicate|Ce produit existe déjà.|This product already exists.|هذا المنتج موجود.
error|Problème. Prenez une photo de ce message.|Problem. Take a photo of this message.|مشكل. صوّري هذه الرسالة.
dash|Tableau de bord|Dashboard|لوحة المعلومات
stock|Stock|Stock|المخزون
ins|Entrées|Stock in|الدخول
outs|Sorties|Stock out|الخروج
reports|Rapports|Reports|التقارير
back|Accueil|Home|الرئيسية
save|Enregistrer|Save|حفظ
cancel|Annuler|Cancel|إلغاء
yes|OK|OK|موافق
tap|Touchez un produit, puis enregistrez.|Tap a product, then save.|اضغطي على المنتج ثم احفظي.
pdf_buy|Liste à acheter|Shopping list|قائمة المشتريات
pdf_day|Mouvements du jour|Today's movements|حركات اليوم
total|Produits|Products|المنتجات
who_in|Fournisseur / apporté par|Supplier / brought by|المورّد / من أحضرها
who_out|Pris par / destination|Taken by / destination|من أخذها / الوجهة
price|Prix unitaire (DH)|Unit price (DH)|ثمن الوحدة (درهم)
amount|Montant (DH)|Amount (DH)|المبلغ (درهم)
sum|Total|Total|المجموع
value|Valeur du stock (DH)|Stock value (DH)|قيمة المخزون (درهم)
month|Achats du mois par fournisseur|This month's purchases by supplier|مشتريات الشهر حسب المورّد
need_who|Écrivez qui.|Say who.|اكتبي من.
who|Qui|Who|من
paid|Prix total payé (DH)|Total price paid (DH)|الثمن الإجمالي (درهم)
excel|Exporter vers Excel|Export to Excel|تصدير إلى Excel
pick|Touchez le produit.|Tap the product.|اضغطي على المنتج."""
T = {l.split("|")[0]: l.split("|")[1:] for l in _T.splitlines()}
LANGS = ["ar", "fr", "en"]
UNITS = ["Pièce / قطعة","Carton / كرتون","Bouteille / قنينة","Paquet / رزمة","Sac / كيس","Boîte / علبة",
         "kg","g","L","ml"]
