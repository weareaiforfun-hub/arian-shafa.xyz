"""Keyword rules that read a rough 'role' from a person's short English Wikidata description.

The FIRST keyword that appears in the description (by position) decides the role, because Wikidata
descriptions usually lead with the main occupation ("Dutch politician, author, poet ..." -> politics).
People with no English description, or no matching keyword, get 'other'. This is an approximation and
is labelled as such on the page.
"""
import re

ROLES = [
    # key, label, keywords (word stems; matched at a word start, case-insensitive)
    ('royal', 'Royalty & nobility', [
        'king', 'queen', 'prince', 'princess', 'emperor', 'empress', 'monarch', 'consort', 'regent', 'duke', 'duchess',
        'archduke', 'archduchess', 'grand duke', 'grand duchess', 'count ', 'countess', 'margrave', 'margravine', 'landgrave',
        'elector', 'electress', 'baron', 'baroness', 'nobleman', 'noblewoman', 'noble', 'aristocrat', 'royal', 'tsar', 'tsarina',
        'czar', 'pharaoh', 'sultan', 'infanta', 'infante', 'dauphin', 'lord of', 'lady of', 'ruler', 'stadtholder', 'stadholder',
        'burgrave', 'viscount', 'marquis', 'marquess', 'marchioness', 'knight', 'sovereign', 'heir', 'kaiser', 'caliph', 'chieftain',
        'house of', 'dynasty', 'dowager', 'crown']),
    ('religion', 'Religion & saints', [
        'saint', 'priest', 'bishop', 'archbishop', 'pope', 'nun', 'monk', 'abbess', 'abbot', 'prioress', 'prior ', 'friar',
        'theologian', 'missionary', 'martyr', 'apostle', 'cardinal', 'pastor', 'clergyman', 'clergy', 'cleric', 'chaplain',
        'biblical', 'prophet', 'rabbi', 'deacon', 'deaconess', 'preacher', 'religious', 'canon', 'jesuit', 'franciscan', 'dominican',
        'benedictine', 'beguine', 'evangelist', 'mystic', 'hermit', 'virgin', 'patriarch', 'imam', 'reformer', 'church', 'hymn', 'blessed', 'venerable', 'mother superior', 'founder of the order',
        'figure in the', 'character in the', 'son of jacob', 'mother of jesus', 'disciple', 'founder of a religious', 'vicar', 'parson',
        'minister of religion', 'patron saint', 'presbyter', 'desert father', 'buddhist', 'hindu', 'monastic']),
    ('politics', 'Politics, law & military', [
        'politician', 'statesman', 'stateswoman', 'mayor', 'burgomaster', 'burgermeister', 'alderman', 'minister', 'president',
        'prime minister', 'chancellor', 'diplomat', 'ambassador', 'lawyer', 'jurist', 'judge', 'magistrate', 'attorney', 'barrister',
        'notary', 'general', 'admiral', 'officer', 'soldier', 'military', 'army', 'naval', 'navy', 'marshal', 'colonel', 'captain',
        'lieutenant', 'commander', 'governor', 'senator', 'deputy', 'member of parliament', 'parliamentarian', 'councillor', 'councilor',
        'civil servant', 'official', 'administrator', 'revolutionary', 'guerrilla',
        'statesperson', 'legislator', 'secretary of state', 'head of state', 'conqueror', 'warrior', 'crusader',
        'police', 'leader', 'federal council', 'vizier', 'flying ace', 'sniper', 'agent', 'firefighter', 'national hero', 'insurgent', 'rebel', 'mp ', 'founder of the state', 'polemarch', 'consul', 'tribune']),
    ('activism', 'Activism & resistance', [
        'resistance', 'partisan', 'freedom fighter', 'trade unionist', 'unionist', 'syndicalist', 'activist', 'feminist',
        'suffragist', 'suffragette', 'women\'s rights', 'human rights', 'civil rights', 'abolitionist', 'pacifist', 'campaigner',
        'social reformer', 'social worker', 'reformer', 'humanitarian', 'anti-fascist', 'antifascist', 'nazi victim', 'victim of',
        'holocaust', 'righteous among the nations', 'labour movement', 'labor movement', 'emancipation', 'women\'s movement',
        'victim']),
    ('arts', 'Arts, letters & media', [
        'writer', 'poet', 'poetess', 'novelist', 'author', 'painter', 'artist', 'sculptor', 'composer', 'musician', 'singer',
        'actor', 'actress', 'architect', 'playwright', 'dramatist', 'photographer', 'journalist', 'film', 'theatre director', 'dancer',
        'choreographer', 'conductor', 'illustrator', 'organist', 'pianist', 'violinist', 'cellist', 'guitarist', 'songwriter',
        'lyricist', 'librettist', 'essayist', 'translator', 'publisher', 'printer', 'engraver', 'lithographer', 'cartoonist',
        'comics', 'designer', 'goldsmith', 'silversmith', 'potter', 'ceramicist', 'craftsman', 'calligrapher', 'chronicler',
        'storyteller', 'children\'s', 'literary', 'literature', 'opera', 'cabaret', 'comedian', 'entertainer', 'circus', 'puppeteer',
        'broadcaster', 'radio', 'television', 'presenter', 'editor', 'columnist', 'critic', 'humorist', 'satirist', 'folk', 'music',
        'jazz', 'rock', 'band', 'troubadour', 'minstrel', 'bard', 'art ', 'arts', 'cinematographer', 'screenwriter', 'printmaker',
        'mural', 'stage', 'theatre', 'theater', 'ballet', 'baroque', 'renaissance', 'romantic', 'impressionist', 'expressionist',
        'woodcarver', 'carver', 'glass', 'fashion', 'tenor', 'soprano', 'baritone', 'bass ', 'mezzo', 'contralto', 'cantor',
        'harpsichordist', 'flautist', 'lutenist', 'woodcut', 'portraitist', 'draughtsman', 'draughtsperson', 'draftsman',
        'tragedian', 'jeweler', 'jeweller', 'lace', 'tailor', 'violonist', 'intendant']),
    ('science', 'Science, scholarship & teaching', [
        'scientist', 'physicist', 'chemist', 'mathematician', 'botanist', 'physician', 'doctor', 'engineer', 'inventor',
        'astronomer', 'biologist', 'geologist', 'geographer', 'zoologist', 'surgeon', 'pharmacist', 'apothecary', 'nurse',
        'midwife', 'anatomist', 'naturalist', 'entomologist', 'ornithologist', 'cartographer', 'meteorologist', 'physiologist',
        'pathologist', 'psychiatrist', 'psychologist', 'neurologist', 'bacteriologist', 'microbiologist', 'geneticist', 'ecologist',
        'agronomist', 'forester', 'horticulturist', 'gardener', 'veterinarian', 'dentist', 'paediatrician', 'pediatrician',
        'gynaecologist', 'gynecologist', 'ophthalmologist', 'archaeologist', 'paleontologist', 'palaeontologist', 'anthropologist',
        'ethnologist', 'linguist', 'philologist', 'historian', 'economist', 'sociologist', 'statistician', 'researcher', 'academic',
        'professor', 'scholar', 'lexicographer', 'librarian', 'archivist', 'egyptologist', 'orientalist', 'mineralogist',
        'crystallographer', 'computer', 'informatics', 'aviation pioneer', 'aviator', 'pilot', 'explorer', 'navigator', 'surveyor', 'medical',
        'medicine', 'science', 'scientific', 'technologist', 'industrial designer', 'builder', 'shipbuilder', 'mechanic',
        'astronaut', 'cosmonaut', 'polar', 'mountaineer', 'philosopher', 'humanist', 'encyclopedist', 'polymath', 'thinker',
        'educator', 'pedagogue', 'teacher', 'biochemist', 'pharmacologist', 'climatologist', 'geophysicist', 'biophysicist',
        'grammarian', 'byzantinist', 'balloonist', 'constructor', 'climber', 'traveler', 'traveller', 'theologist', 'educationist', 'school', 'headmaster', 'headmistress', 'founder of a school']),
    ('business', 'Business & philanthropy', [
        'philanthropist', 'benefactress', 'benefactor', 'donor', 'patroness',
        'businessman', 'businesswoman', 'businessperson', 'entrepreneur', 'industrialist', 'merchant', 'banker', 'manufacturer',
        'trader', 'brewer', 'benefactor', 'patron', 'landowner', 'shipowner', 'financier', 'magnate',
        'publisher and', 'founder of the company', 'company founder', 'factory owner', 'innkeeper', 'hotelier', 'farmer', 'miller',
        'baker', 'butcher', 'shopkeeper', 'investor', 'real estate', 'donor']),
    ('sport', 'Sport', [
        'footballer', 'football', 'athlete', 'cyclist', 'swimmer', 'boxer', 'tennis', 'skater', 'skier', 'runner', 'sprinter',
        'olympic', 'sportsman', 'sportswoman', 'sportsperson', 'racing', 'racer', 'driver', 'rower', 'chess', 'gymnast',
        'wrestler', 'jockey', 'coach', 'player', 'champion', 'equestrian', 'trainer', 'basketball', 'volleyball', 'handball', 'hockey', 'golfer', 'sailor', 'sport']),
]
LABEL = {k: l for k, l, _ in ROLES}
LABEL['other'] = 'Other or no description'

_pats = []
for key, _, kws in ROLES:
    for kw in kws:
        _pats.append((re.compile(r'(?<![a-z])' + re.escape(kw.lower())), key))


def role_of(desc):
    if not desc:
        return 'other'
    s = desc.lower()
    best = None
    for pat, key in _pats:
        m = pat.search(s)
        if m and (best is None or m.start() < best[0]):
            best = (m.start(), key)
    return best[1] if best else 'other'
