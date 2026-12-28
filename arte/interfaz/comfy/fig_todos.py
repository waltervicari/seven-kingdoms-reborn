import sys; sys.path.insert(0,'.')
exec(open('fig.py').read().split('J=[')[0])
steel=(135,138,145); wood=(135,100,70); gold=(200,155,55); skin=(190,135,95); mail=(125,115,105); cloth=(150,105,75); red=(150,55,40); iron=(100,98,100)
R={
 'al_fuerte':('a medieval peasant walking towards a stone castle tower',cloth),'anima':('a raised steel sword shining with golden rays',gold),
 'astillero':('a wooden ship hull with a shipwright mallet',wood),'bandera':('a red silk war banner waving on a wooden pole',red),
 'bomba':('a black iron bomb with a burning fuse and sparks',(70,70,75)),'cambia':('two curved forged bronze arrows turning in a circle',(170,115,60)),
 'cancela':('two crossed wooden beams painted deep red with iron nails',red),'corre':('a medieval messenger in tunic running',cloth),
 'cortado':('a broken rusty iron chain',iron),'cura':('two healing human hands above a glowing golden star',skin),
 'desembarca':('a medieval soldier walking down a wooden ship gangplank',wood),'elefante':('head of an indian war elephant with tusks and ornate cloth',(125,115,110)),
 'engranaje':('a forged bronze cog wheel',(170,120,60)),'enlace':('two interlocked forged iron chain links',iron),
 'entra':('an arrow pointing into the open door of a timber house with a red tiled roof',wood),'espada':('a forged steel arming sword with brass crossguard',steel),
 'estrella':('a polished gold five pointed star medallion',gold),'gente':('three medieval villagers in coloured wool tunics',cloth),
 'invoca':('a priest in long robes raising both arms in prayer',(150,120,90)),'llave':('a forged iron spanner wrench tool',iron),
 'lluvia':('a grey storm cloud with falling blue rain drops',(120,140,170)),'medalla':('a gold military medal with a star on a red ribbon',gold),
 'mente':('a marble bust head in profile with a carved spiral on the temple',(200,190,170)),'mueve':('a red arrow pointing down into a bronze ring on the ground',red),
 'ojo':('a realistic human eye with brown iris, carved amulet',skin),'pico':('a mining pickaxe with iron head and oak handle',(125,100,75)),
 'prohibido':('a red enamelled iron ring with a diagonal bar',red),'punal':('a steel dagger with leather grip',steel),
 'salen':('a medieval villager walking next to a wooden arrow sign',cloth),'saluda':('a cheering medieval man with both arms raised',cloth),
 'tachado':('a human eye covered by two crossed dark wooden sticks',(150,100,80)),'telescopio':('a brass spyglass telescope on a wooden tripod',(175,135,65)),
 'toma':('an old ornate golden key',gold),'tornado':('a swirling grey tornado funnel of dust',(140,125,105)),
 'vigila':('an open watchful human eye set in a bronze amulet',(170,120,70)),'zarpa':('a wooden sailing ship with a full canvas sail',wood),
}
for k,q in enumerate(['a heap of three lumps of raw reddish clay','rough green copper ore crystals in brown rock','rough grey iron ore rocks with metallic shine','a ribbed terracotta pottery jar','a hammered copper pot','a forged steel tankard with handle'],1):
    R[f'bien_{k}']=(q,None)
def ent(n,c):
    if c: return entrada(n,c)
    a=Image.open(F+f'figura_{n}.webp').convert('RGBA'); f=Image.new('RGB',a.size,(206,196,172)); f.paste(a,(0,0),a); return f.resize((a.width*6,a.height*6),1)
for n,(q,c) in R.items(): cola('f_'+n,ent(n,c),base.format(q),no,1201,.62)
print(len(R))
