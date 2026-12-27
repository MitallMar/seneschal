"""Terms used for finding pieces, not a proof of interchangeable geometry."""
import re
from . import HOME,read,require
PALETTE=read(HOME/'surfaces.json')
MATS=PALETTE['paints']
ROLES={
 'haft':('Древко · рукоять','haft|wood shaft|grip core|grip wood|oxblood.*core'),
 'grip':('Хват · обмотка','grip|palm|oxblood|binding|seamwrap|wrap.seam|leather.bar|hilt'),
 'blade':('Лезвие · клинок','blade|hone|steel.bit|steel.leaf|fuller|lozenge'),
 'guard':('Гарда','quillons|guard'),
 'pommel':('Навершие · пятка','wheel|butt|heel|pommel|bronze.end'),
 'poll':('Обух','poll|counter'),
 'head':('Боёк · голова','strike|strik|hammer|arch|face|jaw|fork|bossleft|bossright|capleft|capright|hoopleft|hoopright|ledge|iron.body|steel.body|step[0-9]|tooth|cheekback|cheekfront'),
 'pin':('Заклёпка · штифт','pin|nail|rivet|stud|peg|tack|bolt|gold.sun|domelet|button|fastener|anchor'),
 'clasp':('Пряжка · застёжка','buckle|clasp|keeper|tongue|latch|lock|axis|ring|tab|bar[0-9]|iron.bar|loop'),
 'strap':('Ремень · лямка','strap|sling|belt|girth|harness|tie|tail|elbow|wrist|lacing|bind|wrap.band'),
 'socket':('Втулка · посадка','socket|collar|cuff|ferrule|key|tenon|eye|joint|stop|hook|seat|bridge|yoke|bed|calyx|hoop'),
 'board':('Основа · доска','board|plank|stave|oak.leaf|oak.back|oak.core|spline|drum|willow|warp|weft|weave|heartwood'),
 'boss':('Умбон · центр','umbo|boss|hub|flange|bezel|flower|pedestal'),
 'rib':('Ребро · усиление','crest|spine|keel|ridge|spring|inlay.joint'),
 'trim':('Край · окантовка','edg|rim|welt|braid|piping|trim|border|bead|lip|thread|seam|lining|fold|hem|return|splash'),
 'mark':('Знак · накладка','mark|badge|plate|midnight|inset|gold.pass|rosette|tendril|bud|seal|stamp|etching|inlay|diamond|slash|pass_'),
 'plate':('Пластина · защита','shield|scale|cap|leaf|shield|shell|horn|cheek|brow|pauldron|steel|lamella|helm|backing|flap|breast'),
 'cloth':('Одежда · ткань','sleeve|leg|cape|cloth|wool|blanket|jacket|quilt|madder|roll|collar|hem|pleat|boot|glove|walking'),
 'body':('Основа · корпус','body|pack|pocket|flap|pouch|lid|canvas|chestnut|olive|gambeson|cover|core|hide'),
 'detail':('Другая деталь','.')
}
def material(source,code,name):
    tag=source.removeprefix('Pass ')
    if tag=='Edge' and code in ('E05','E31','E12','E36'):return 'polish'
    if tag=='Edge' and 'warp' in name:return 'willow'
    if code in ('E21','EQ34'):
        if 'roll' in name.lower() and 'wool' in name.lower():return 'cloth'
        if 'canvas' in name.lower():return 'canvas'
        if 'brass' in name.lower() or 'clasp' in name.lower():return 'brass'
    require(tag in PALETTE['from'],'unmapped material '+tag+' '+code+' '+name)
    return PALETTE['from'][tag]
def role(code,name):
    n=name.lower()
    if n.startswith(('edge_left','edge_right','edge_step','edge_strike','edge_face')):return 'head'
    if 'piping' in n or n.startswith('thread_'):return 'trim'
    if code.startswith('E') and 'binding' in n and code!='E02':return 'trim'
    if n.startswith('steel_eye'):return 'socket'
    if n.startswith('steel_') and code=='E05' and re.search('counter|poll',n):return 'poll'
    if code=='E31' and re.search('arch|neck|foot|ear|tooth',n):return 'head'
    if 'straight quillon' in n:return 'guard'
    if n=='oxblood · core':return 'haft'
    if 'blade and fuller' in n:return 'blade'
    if 'oak_leaf' in n:return 'board'
    if n.startswith('edge_warp'):return 'board'
    if n.startswith('iron_poll') and code=='E05':return 'poll'
    if n.startswith('brass_ferrule') and code.startswith('EQ'):return 'boss'
    if 'neck' in n and code=='E31':return 'head'
    if n.startswith('steel_shield'):return 'plate'
    if 'buckle' in n:return 'clasp'
    if code=='E31' and n=='edge_poll':return 'head'
    if 'brow' in n and 'rivet' in n:return 'pin'
    if 'steel_boss' in n:return 'boss'
    if 'pass badge' in n or 'brow mark' in n:return 'mark'
    for k,(_,pattern) in ROLES.items():
        if re.search(pattern,n):return k
    return 'detail'
