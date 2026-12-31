from touchstone.paths import CACHE_DIR
from touchstone.appraisal.engine import RULES
import json,time,urllib.request,math,gzip

URL='https://web.poecdn.com/api/currency-exchange/poe2/'
CACHE=CACHE_DIR/'market.json'
IDS={
 'Exalted Orb':'CurrencyAddModToRare','Chaos Orb':'CurrencyRerollRare','Divine Orb':'CurrencyModValues',
 'Orb of Augmentation':'CurrencyAddModToMagic','Regal Orb':'CurrencyUpgradeMagicToRare',
 'Greater Essence of Insulation':'CurrencyGreaterEssenceFireResist',
 'Greater Essence of Thawing':'CurrencyGreaterEssenceColdResist',
 'Greater Essence of Grounding':'CurrencyGreaterEssenceLightningResist',
 'Omen of Dextral Exaltation':'OmenOnExaltAddSuffixes','Greater Exalted Orb':'CurrencyAddModToRare2',
 'Preserved Rib':'AbyssalBenchTicketArmour'}
IDS.update({'Omen of Sinistral Exaltation':'OmenOnExaltAddPrefixes',
            'Omen of Dextral Annulment':'OmenOnAnnulRemoveSuffixes',
            'Omen of Sinistral Necromancy':'OmenOnAbyssAddPrefixes',
            'Omen of Dextral Necromancy':'OmenOnAbyssAddSuffixes',
            'Preserved Jawbone':'AbyssalBenchTicketWeapon',
            'Ancient Jawbone':'AbyssalBenchTicketWeaponHigh',
            'Ancient Rib':'AbyssalBenchTicketArmourHigh',
            'Preserved Collarbone':'AbyssalBenchTicketJewellery',
            'Ancient Collarbone':'AbyssalBenchTicketJewelleryHigh',
            'Altered Collarbone':'AbyssalBenchTicketBreach',
            'Omen of Light':'OmenOnAnnulRemoveAbyssMod',
            'Orb of Annulment':'CurrencyRemoveMod',
            'Omen of Abyssal Echoes':'OmenOnAbyssRerollOptions',
            'Omen of Sinistral Annulment':'OmenOnAnnulRemovePrefixes',
            'Omen of Sinistral Coronation':'OmenOnRegalPrefix',
            'Preserved Cranium':'AbyssalBenchTicketJewel',
            'Orb of Transmutation':'CurrencyUpgradeToMagic',
            'Perfect Orb of Transmutation':'CurrencyUpgradeToMagic3',
            'Greater Orb of Transmutation':'CurrencyUpgradeToMagic2',
            'Perfect Orb of Augmentation':'CurrencyAddModToMagic3',
            'Greater Orb of Augmentation':'CurrencyAddModToMagic2',
            'Greater Regal Orb':'CurrencyUpgradeMagicToRare2',
            'Perfect Regal Orb':'CurrencyUpgradeMagicToRare3',
            'Perfect Exalted Orb':'CurrencyAddModToRare3',
            'Greater Chaos Orb':'CurrencyRerollRare2','Perfect Chaos Orb':'CurrencyRerollRare3',
            'Orb of Alchemy':'CurrencyUpgradeToRare',
            'Omen of Greater Exaltation':'OmenOnExaltAddTwoMods',
            'Omen of Catalysing Exaltation':'OmenOnExaltConsumeQuality'})
for name,key in {'the Body':'Life','the Mind':'Mana','Command':'Ally','Haste':'Speed','Alacrity':'SpeedCaster',
                 'Abrasion':'Physical','Sorcery':'Caster','Enhancement':'Defences','the Infinite':'Attribute',
                 'Flames':'Fire','Electricity':'Lightning','Ice':'Cold','Seeking':'Critical','Opulence':'Rarity',
                 'Battle':'Attack','Ruin':'Chaos'}.items():
    IDS['Greater Essence of '+name]='CurrencyGreaterEssence'+key
for name,key in zip("Flesh Neural Carapace Uul-Netol's Xoph's Tul's Esh's Chayula's Reaver Sibilant Skittering Adaptive Necrotic".split(),
                    'Life Mana Defences Physical Fire Cold Lightning Chaos Attack Caster Speed Attribute Minion'.split()):
    IDS[name+' Catalyst']='CurrencyJewelleryQuality'+key
IDS.update({
 'Fracturing Orb':'CurrencyFractureRare',
 'Omen of Whittling':'OmenOnChaosLowestLevelMod',
 'Essence of Hysteria':'CurrencyCorruptedEssenceHysteria',
 'Essence of the Breach':'CurrencyCorruptedEssenceBreach'})
for hand,side in [('Sinistral','Prefix'),('Dextral','Suffix')]:
    IDS['Omen of '+hand+' Erasure']='OmenOnChaos'+side
    IDS['Omen of '+hand+' Crystallisation']='OmenOnPerfectEssence'+side
for family,names in [('Weapon',['Sanguine Iron','Sovereign Iron']),('Armour',['Incurable Hide','Undying Hide']),('Jewellery',['Auric Gold','Eternal Gold'])]:
    for name,suffix in zip(names,['','High']):
        IDS[name]='ConquerorsReforge'+family+suffix
NAMES=list(IDS)

def save(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,indent=2),encoding='utf8')
    tmp.replace(path)

def read(path):
    try:
        d=json.loads(path.read_text(encoding='utf-8-sig'))
        return d if d.get('league',RULES['league'])==RULES['league'] else {}
    except (OSError,ValueError):
        return {}

def parse_exchange(data,hour):
    if data['next_change_id']!=hour+3600:
        raise ValueError('Hourly trades not published yet')
    rates={'Exalted Orb':1}
    volumes={}
    ex='Metadata/Items/Currency/'+IDS['Exalted Orb']
    lookup={'Metadata/Items/Currency/'+k:n for n,k in IDS.items()}
    for row in data['markets']:
        if row['league']!=RULES['league']:
            continue
        v=row['volume_traded']
        if v.get(ex,0)<=0 or len(v)!=2:
            continue
        other=next(k for k in v if k!=ex)
        if other in lookup and v[other]>0:
            rates[lookup[other]]=v[ex]/v[other]
            volumes[lookup[other]]=v[other]
    if not {'Divine Orb','Chaos Orb'}<=rates.keys():
        raise ValueError('Insufficient trades for '+RULES['league'])
    return {'league':RULES['league'],'time':time.time(),'hour':hour,'rates':rates,'volumes':volumes}

def refresh():
    old=read(CACHE)
    hour=(int(time.time())//3600-1)*3600
    if old.get('hour',0)>=hour and old.get('schema')==len(IDS):
        return old
    req=urllib.request.Request(URL+str(hour),headers={'User-Agent':'Touchstone/2.0 personal PoE2 price checker','Accept-Encoding':'gzip'})
    with urllib.request.urlopen(req,timeout=18) as resp:
        body=resp.read(24000000)
        if resp.headers.get('Content-Encoding')=='gzip':
            body=gzip.decompress(body)
    data=parse_exchange(json.loads(body),hour)
    data['schema']=len(IDS)
    save(CACHE,data)
    return data

def unit_cost(k,rates):
    count,sep,key=k.partition(' × ')
    rate=rates.get(key if sep else k)
    return rate*int(count) if rate and sep else rate

def estimate(steps,rates):
    if not steps:
        return ''
    missing={k for k,_ in steps if not unit_cost(k,rates)}
    if missing:
        return 'Missing prices • '+', '.join(sorted(missing))
    total=sum(unit_cost(k,rates) for k,_ in steps)
    return display_cost(total,rates)


def display_cost(total,rates):
    if total is None:return 'Price unavailable'
    choices=[(total,'ex')]
    for name,unit in [('Chaos Orb','chaos'),('Divine Orb','div')]:
        rate=rates.get(name)
        if rate and rate>0:choices.append((total/rate,unit))
    def score(pair):
        amount=pair[0]
        if 1<=amount<=100:return (0,round(abs(amount-round(amount)),10),amount)
        return (1,1/amount if 0<amount<1 else amount/100)
    value,unit=min(choices,key=score)
    if 0<value<.001:return '<0.001 '+unit
    return f'{value:,.3f}'.rstrip('0').rstrip('.')+' '+unit


if __name__=='__main__':
    print(refresh())
