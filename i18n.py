# key: French | English | Arabic
_T = """user|Utilisateur|Username|اسم المستخدم
pw|Mot de passe (4 min.)|Password (4 min.)|كلمة المرور (4 على الأقل)
login|Se connecter|Log in|تسجيل الدخول
create|Créer le compte admin|Create admin account|إنشاء حساب المدير
dash|Tableau de bord|Dashboard|لوحة التحكم
stock|Stock|Stock|المخزون
hist|Historique et rapports|History and reports|السجل والتقارير
conf|Paramètres|Settings|الإعدادات
name|Produit|Product|المنتج
cat|Catégorie|Category|الفئة
qty|Quantité|Quantity|الكمية
unit|Unité|Unit|الوحدة
min|Seuil minimum|Minimum|الحد الأدنى
status|État|Status|الحالة
ok|Normal|Normal|عادي
low|Stock faible|Low stock|مخزون منخفض
out|Rupture|Out of stock|نفد
total|Produits|Products|المنتجات
today_in|Entrées aujourd'hui|Entries today|الإدخالات اليوم
today_out|Sorties aujourd'hui|Exits today|الإخراجات اليوم
search|Rechercher|Search|بحث
new|Nouveau produit|New product|منتج جديد
edit|Modifier|Edit|تعديل
IN|Entrée|Stock in|إدخال
OUT|Sortie|Stock out|إخراج
FIX|Comptage|Count|جرد
archive|Archiver|Archive|أرشفة
note|Commentaire / destination / motif|Comment / destination / reason|ملاحظة / الوجهة / السبب
sure|Confirmer l'opération ?|Confirm this operation?|تأكيد العملية؟
date|Date|Date|التاريخ
type|Type|Type|النوع
before|Avant|Before|قبل
after|Après|After|بعد
by|Par|By|بواسطة
from|Du|From|من
to|Au|To|إلى
pdf_h|PDF mouvements|Movements PDF|تقرير الحركات PDF
pdf_s|PDF inventaire|Inventory PDF|تقرير الجرد PDF
backup|Sauvegarder (USB)|Back up (USB)|نسخ احتياطي (USB)
add_user|Ajouter le 2e utilisateur|Add 2nd user|إضافة المستخدم الثاني
add_cat|Ajouter une catégorie|Add category|إضافة فئة
done|Terminé|Done|تم
select|Sélectionnez un produit.|Select a product.|اختر منتجاً.
bad_qty|Quantité invalide.|Invalid quantity.|كمية غير صالحة.
not_enough|Stock insuffisant.|Not enough stock.|المخزون غير كافٍ.
need_note|Indiquez le motif.|Give a reason.|اكتب السبب.
bad_login|Identifiants incorrects.|Wrong login.|بيانات الدخول خاطئة.
bad_user|Nom requis, mot de passe de 4 caractères min.|Name required, password 4+ characters.|الاسم مطلوب وكلمة المرور 4 أحرف على الأقل.
bad_name|Nom requis.|Name required.|الاسم مطلوب.
duplicate|Ce nom existe déjà.|This name already exists.|هذا الاسم موجود.
two_max|Deux utilisateurs maximum.|Two users maximum.|مستخدمان كحد أقصى.
error|Erreur. Rien n'a été modifié.|Error. Nothing was changed.|خطأ. لم يتغير شيء."""
T = {l.split("|")[0]: l.split("|")[1:] for l in _T.splitlines()}
LANGS = ["fr", "en", "ar"]
UNITS = ["Pièce / قطعة","Carton / كرتون","Bouteille / قنينة","Paquet / رزمة","Sac / كيس","Boîte / علبة",
         "kg","g","L","ml"]
