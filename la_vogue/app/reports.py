from .core import fmt, now

def generate(store, uid, path, title, start, end, tr):
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, LongTable, TableStyle
    from xml.sax.saxutils import escape
    user=store.user(uid)
    if user['role']!='admin' and not user['reports']: raise ValueError('permission')
    styles=getSampleStyleSheet(); doc=SimpleDocTemplate(str(path),pagesize=landscape(A4),rightMargin=25,leftMargin=25,topMargin=30,bottomMargin=30)
    def para(s): return Paragraph(escape(str(s)),styles['BodyText'])
    story=[Paragraph('LA VOGUE | '+escape(title),styles['Title']),para(tr('Généré le','Generated')+' '+now())]
    if title!=tr('Inventaire complet','Complete inventory'):
        story.append(para(start+' — '+end))
        rows=store.rows('SELECT m.*,p.name,u.name AS username FROM movements m JOIN products p ON p.id=m.product JOIN users u ON u.id=m.user WHERE substr(m.date,1,10) BETWEEN ? AND ? ORDER BY m.id',(start,end))
        balances={}
        for r in rows:
            k=(r['product'],r['name'],r['unit']); b=balances.setdefault(k,[r['previous'],0,0,r['balance']]); b[1 if r['kind']=='IN' else 2]+=r['amount']; b[3]=r['balance']
        # Include products without movements during the period using the last balance before the period.
        for p in store.rows('SELECT * FROM products'):
            k=(p['id'],p['name'],p['unit'])
            if k not in balances:
                prev=store.rows('SELECT balance FROM movements WHERE product=? AND substr(date,1,10)<? ORDER BY id DESC LIMIT 1',(p['id'],start)); v=prev[0][0] if prev else 0; balances[k]=[v,0,0,v]
        data=[[tr('Produit','Product'),tr('Unité','Unit'),tr('Ouverture','Opening'),tr('Entrées','In'),tr('Sorties','Out'),tr('Clôture','Closing')]]
        data += [[k[1],k[2]]+[fmt(x) for x in b] for k,b in balances.items()]
        add_table(story,data,para,colors,LongTable,TableStyle)
        story.append(Spacer(1,12)); story.append(para(tr('Mouvements','Movements')+': '+str(len(rows))))
        data=[[tr('Date','Date'),tr('Produit','Product'),tr('Type','Type'),tr('Quantité','Quantity'),tr('Utilisateur','User'),tr('Commentaire','Comment')]]
        data += [[r['date'],r['name'],r['kind'],fmt(r['amount'])+' '+r['unit'],r['username'],r['comment']] for r in rows]
    else:
        data=[[tr('Produit','Product'),tr('Catégorie','Category'),tr('Quantité','Quantity'),tr('Unité','Unit'),tr('Seuil','Minimum'),tr('État','Status')]]
        for r in store.rows('SELECT p.*,c.name AS cat FROM products p JOIN categories c ON c.id=p.category WHERE p.active=1 ORDER BY c.name,p.name'):
            status=tr('Épuisé','Out of stock') if not r['quantity'] else tr('Faible','Low') if r['quantity']<=r['minimum'] else tr('Normal','Normal')
            data.append([r['name'],r['cat'],fmt(r['quantity']),r['unit'],fmt(r['minimum']),status])
    add_table(story,data,para,colors,LongTable,TableStyle)
    def footer(canvas,doc):
        canvas.setFont('Helvetica',9); canvas.drawRightString(810,15,'LA VOGUE  |  '+str(doc.page))
    doc.build(story,onFirstPage=footer,onLaterPages=footer)

def add_table(story,data,para,colors,LongTable,TableStyle):
    t=LongTable([[para(v) for v in row] for row in data],repeatRows=1, hAlign='LEFT')
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.lightsteelblue),('GRID',(0,0),(-1,-1),0.3,colors.grey),('VALIGN',(0,0),(-1,-1),'TOP')]))
    story.append(t)
