# key|French|English|Arabic
_T="""stock|Stock|Stock|المخزون
ins|Entrée|Stock in|دخول السلعة
outs|Sortie|Stock out|خروج السلعة
hist|Historique|History|السجل
reports|Rapports|Reports|التقارير
settings|Paramètres|Settings|الإعدادات
name|Produit|Product|المنتج
cat|Catégorie|Category|الفئة
qty|Quantité|Quantity|الكمية
unit|Unité|Unit|الوحدة
sub|Sous-unité (facultatif)|Sub unit (optional)|وحدة صغيرة (اختياري)
per|Combien de sous-unités par unité|Sub units in one unit|عدد الوحدات الصغيرة في الوحدة
supplier|Fournisseur|Supplier|المورّد
who|Pris par / destination|Taken by / destination|من أخذها / الوجهة
payer|Payé par|Paid by|دفع من طرف
price|Prix total payé|Total price paid|الثمن الإجمالي
min|Prévenir quand il reste|Warn me when left|نبهني عندما يبقى
last|Dernière entrée|Last entry|آخر دخول
status|État|Status|الحالة
ok|Bien|Fine|كافٍ
low|Presque fini|Almost done|قارب على النفاد
out|Fini|Finished|نفد
date|Date|Date|التاريخ
type|Type|Type|النوع
IN|Entrée|In|دخول
OUT|Sortie|Out|خروج
FIX|Correction|Correction|تصحيح
after|Reste|Remaining|الباقي
amount|Montant|Amount|المبلغ
search|Chercher un produit...|Find a product...|ابحث عن منتج...
pick|Choisissez un produit dans la liste|Pick a product from the list|اختر منتجاً من القائمة
save|Enregistrer|Save|حفظ
cancel|Annuler|Cancel|إلغاء
new|+ Nouveau produit|+ New product|+ منتج جديد
edit|Modifier (double clic)|Edit (double click)|تعديل (نقرتان)
remove|Supprimer ce produit|Remove this product|حذف المنتج
undo|Annuler la dernière opération|Undo last operation|إلغاء آخر عملية
done|Enregistré|Saved|تم الحفظ
r_today|Mouvements du jour|Today's movements|حركات اليوم
r_stock|Stock complet|Full stock|المخزون الكامل
r_low|Presque finis|Almost finished|المنتجات القاربة على النفاد
r_buy|Achats par fournisseur (30 jours)|Purchases by supplier (30 days)|المشتريات حسب المورّد (30 يوماً)
r_used|Consommation (30 jours)|Consumption (30 days)|الاستهلاك (30 يوماً)
r_all|Tout l'historique|Full history|السجل الكامل
language|Langue|Language|اللغة
big|Grand texte|Large text|خط كبير
shop|Nom du commerce|Business name|اسم المحل
currency|Devise|Currency|العملة
warn|Seuil d'alerte par défaut|Default warning level|حد التنبيه الافتراضي
addcat|Ajouter une catégorie|Add a category|إضافة فئة
rencat|Renommer une catégorie|Rename a category|تغيير اسم فئة
addunit|Ajouter une unité|Add a unit|إضافة وحدة
usb|Dossier de copie automatique (USB)|Automatic copy folder (USB)|مجلد النسخ التلقائي (USB)
backup|Sauvegarder maintenant|Back up now|نسخ احتياطي الآن
restore|Restaurer une sauvegarde|Restore a backup|استرجاع نسخة
sure|Remplacer toutes les données actuelles ?|Replace all current data?|استبدال كل البيانات الحالية؟
total|Total|Total|المجموع
bad_qty|Quantité invalide.|Invalid quantity.|كمية غير صالحة.
not_enough|Pas assez en stock.|Not enough in stock.|الكمية غير كافية.
need_who|Remplissez le nom.|Fill in the name.|املأ الاسم.
need_note|Indiquez le motif.|Give a reason.|اكتب السبب.
bad_name|Écrivez le nom.|Enter the name.|اكتب الاسم.
duplicate|Ce nom existe déjà.|This name already exists.|هذا الاسم موجود.
nothing|Rien à annuler.|Nothing to undo.|لا يوجد ما يمكن إلغاؤه.
error|Problème. Prenez une photo.|Problem. Take a photo.|مشكل. خذ صورة."""
T={l.split("|")[0]:l.split("|")[1:] for l in _T.splitlines()}
LANGS=["ar","fr","en"]
UNITS=["Pièce / قطعة","Carton / كرتون","Bouteille / قنينة","Paquet / رزمة","Sac / كيس","Boîte / علبة","kg","g","L","ml"]
