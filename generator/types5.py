"""Verbal, and Memory & Concentration. Every function takes (rng, lv) with lv 1-5.
Memory questions carry q.flash (shown for q.secs seconds, then hidden), so these two skills are for the practice app, not for paper."""
from make_sheets import Q, mc, nums_near

LABEL = {'w_opposite': 'Opposites', 'w_meaning': 'Same meaning', 'w_odd': 'Odd word', 'w_analogy': 'Word pairs', 'w_sentence': 'Sentences',
         'w_jumble': 'Jumbled letters', 'w_abc': 'ABC order', 'w_rhyme': 'Rhymes', 'w_form': 'Grammar', 'w_compound': 'Joined words',
         'm_gone': 'Remember: what was missing', 'm_place': 'Remember: position', 'm_after': 'Remember: what came next', 'm_number': 'Remember: number',
         'm_backwards': 'Remember: backwards', 'm_colours': 'Remember: colours', 'c_count': 'Count carefully', 'c_match': 'Exact match',
         'c_letter': 'Find the letter', 'c_steps': 'Follow the steps'}


def bank(text):
    """One item per line: tier|prompt|answer|wrong,wrong,wrong|reason shown after answering (optional)"""
    return [(int(t), p, a, w.split(','), ''.join(why)) for t, p, a, w, *why in (line.split('|') for line in text.strip().splitlines())]


def pick(rng, items, lv, key):
    """An item from this level's two tiers, not repeated within a sheet (remembered on the sheet's own rng)."""
    used = rng.__dict__.setdefault('_used', set())
    pool = [b for b in items if max(1, lv - 1) <= b[0] <= lv]
    free = [b for b in pool if (key, b[1]) not in used] or pool
    b = rng.choice(free); used.add((key, b[1])); return b


def from_bank(rng, items, lv, key, ask, why):
    _, p, ans, wr, note = pick(rng, items, lv, key)
    opts, a = mc(rng, ans, wr)
    return Q(ask.format(p), opts, a, why.format(p, ans, note))


OPPOSITE = bank("""
1|hot|cold|warm,red,soft|Hot tea can burn you; cold ice cream makes you shiver. Warm is only a little bit hot, so it is not the opposite.
1|big|small|tall,round,heavy|An elephant is big and an ant is small: they are at the two ends of size.
1|up|down|over,in,near|A ball goes up into the air, then falls down. They are opposite directions.
1|day|night|sun,noon,week|Day is when it is light; night is when it is dark.
1|happy|sad|glad,funny,kind|Happy is a smiling feeling; sad is a crying feeling. 'Glad' means the same as happy.
1|open|shut|wide,door,big|You can walk through an open door, but not a shut one.
1|fast|slow|quick,run,late|A rocket is fast and a snail is slow. 'Quick' means the same as fast.
1|wet|dry|cold,rainy,damp|Wet things have water on them; dry things have none.
2|early|late|soon,first,morning|Early is before the right time; late is after it.
2|full|empty|heavy,half,more|A full glass has no room for more; an empty glass has nothing in it.
2|hard|soft|tough,rough,strong|A hard stone will not squash; a soft pillow will.
2|begin|end|start,go,first|To begin is to start something; to end is to finish it. 'Start' means the same as begin.
2|above|below|over,high,beside|Above means higher than something; below means lower than it.
2|noisy|quiet|loud,busy,angry|A noisy room is full of sound; a quiet one has very little.
2|win|lose|play,score,beat|The team that wins comes first; the team that loses does not.
3|brave|cowardly|bold,strong,proud|A brave person faces what scares them; a cowardly person runs from it. 'Bold' means the same as brave.
3|arrive|depart|reach,enter,travel|To arrive is to get to a place; to depart is to leave it.
3|ancient|modern|old,broken,famous|Ancient means very, very old; modern means new, of today.
3|accept|refuse|take,agree,receive|To accept is to say yes to something; to refuse is to say no.
3|shallow|deep|narrow,flat,low|Shallow water only covers your feet; deep water goes far down.
3|polite|rude|kind,quiet,shy|A polite person says please and thank you; a rude person has bad manners.
4|expand|shrink|grow,stretch,spread|To expand is to get bigger; to shrink is to get smaller.
4|generous|selfish|giving,gentle,wealthy|A generous person likes to share; a selfish person keeps everything.
4|victory|defeat|success,battle,prize|A victory is a win; a defeat is a loss. 'Success' is close to victory.
4|rough|smooth|coarse,sharp,bumpy|Rough things feel bumpy; smooth things feel flat and even.
4|permit|forbid|allow,invite,help|To permit is to say you may; to forbid is to say you must not.
4|increase|reduce|raise,add,enlarge|To increase is to make more; to reduce is to make less.
5|scarce|plentiful|rare,tiny,costly|Scarce means there is hardly any; plentiful means there is lots.
5|humble|arrogant|modest,simple,timid|A humble person does not show off; an arrogant person thinks they are better than others.
5|temporary|permanent|brief,recent,sudden|Temporary lasts only a short while; permanent lasts for good.
5|cautious|reckless|careful,alert,slow|A cautious person thinks before acting; a reckless one does not care about danger.
5|conceal|reveal|hide,cover,bury|To conceal is to hide; to reveal is to show. 'Hide' and 'cover' mean the same as conceal.
5|hostile|friendly|angry,fierce,distant|Hostile means acting like an enemy; friendly means acting like a friend.
""")
MEANING = bank("""
1|big|large|tiny,thin,short|Both describe something of great size.
1|happy|glad|sad,cross,tired|Both are the smiling feeling.
1|quick|fast|slow,late,heavy|Both mean moving or doing something with speed.
1|small|little|huge,long,wide|Both describe something of tiny size.
1|begin|start|stop,finish,wait|Both mean the first step of doing something.
1|shout|yell|whisper,sleep,listen|Both mean to call out in a very loud voice.
2|present|gift|party,cake,card|Both are something you give to someone, often on a birthday.
2|correct|right|wrong,rough,round|Both mean there is no mistake.
2|angry|cross|calm,shy,glad|Both describe the feeling when something upsets you and you want to shout. 'Calm' is the opposite.
2|silent|quiet|noisy,bright,quick|Both mean making little or no noise. 'Noisy' is the opposite.
2|choose|pick|lose,drop,break|Both mean to take the one you want.
2|shut|close|open,push,lift|Both mean the opposite of open.
3|brave|courageous|afraid,careless,cruel|Both describe someone who faces danger even when scared.
3|enormous|huge|narrow,ordinary,minute|Both mean very, very big.
3|difficult|hard|simple,pleasant,short|Both describe something that takes a lot of effort. 'Simple' is the opposite.
3|reply|answer|ask,remind,refuse|Both mean to say or write something back.
3|peculiar|strange|normal,pretty,plain|Both mean odd, not what you would expect.
3|assist|help|annoy,watch,delay|Both mean to make a job easier for someone.
4|rapid|swift|sluggish,steady,late|Both mean very fast. 'Sluggish' is the opposite.
4|furious|enraged|pleased,worried,bored|Both mean very, very angry.
4|purchase|buy|sell,borrow,waste|Both mean to get something by paying money for it.
4|fragile|delicate|sturdy,heavy,rusty|Both mean easy to break. 'Sturdy' is the opposite.
4|gather|collect|scatter,divide,discard|Both mean to bring things together. 'Scatter' is the opposite.
4|observe|notice|ignore,imagine,forget|Both mean to see something and pay attention to it.
5|abundant|plentiful|scarce,expensive,empty|Both mean more than enough. 'Scarce' is the opposite.
5|diligent|hardworking|lazy,clever,talkative|Both describe someone who keeps at a job with care. 'Lazy' is the opposite.
5|reluctant|unwilling|eager,certain,grateful|Both mean not wanting to do something. 'Eager' is the opposite.
5|vivid|bright|faded,dull,hidden|Both describe colours or pictures that are strong and clear. 'Faded' is the opposite.
5|conclude|finish|continue,argue,invite|Both mean to come to the end of something.
5|peril|danger|safety,comfort,treasure|Both mean something that could hurt you. 'Safety' is the opposite.
""")
ODD = bank("""
1|cat, dog, cow|chair|goat,hen,pig|are animals: they are alive, they eat and they move. A chair is not alive.
1|red, blue, green|apple|pink,black,white|are names of colours. An apple is a fruit: it has a colour, but it is not a colour.
1|hand, foot, nose|shoe|ear,knee,eye|are parts of your body. A shoe is something you wear, not a part of you.
1|milk, water, juice|bread|tea,lassi,soup|are liquids: you drink or sip them. Bread is solid food that you chew.
2|car, bus, train|road|van,tram,truck|are vehicles: they move and carry people or things. A road does not move; vehicles travel along it.
2|doctor, teacher, pilot|hospital|farmer,chef,nurse|are people who do a job. A hospital is a place where some of them work.
2|circle, square, triangle|colour|oval,rectangle,star|are shapes: you can draw the outline of each. Colour is what you fill a shape with.
2|January, March, June|Monday|April,July,August|are months of the year. Monday is a day of the week.
3|violin, guitar, drum|music|flute,piano,trumpet|are instruments that you play. Music is the sound that comes out of them.
3|Mars, Venus, Saturn|Moon|Jupiter,Neptune,Mercury|are planets that go around the Sun. The Moon goes around the Earth, so it is not a planet.
3|whale, dolphin, bat|shark|elephant,monkey,horse|are mammals: their babies drink milk from the mother. A shark is a fish.
3|run, jump, swim|quickly|climb,skip,crawl|are action words: things you do. 'Quickly' only tells how you do them.
4|oak, mango, neem|rose|banyan,pine,palm|are trees with tall trunks. A rose grows on a small bush.
4|joy, fear, anger|friend|sadness,surprise,pride|are feelings inside you. A friend is a person.
4|metre, litre, gram|ruler|kilometre,millilitre,kilogram|are units that say how long, how much or how heavy. A ruler is a tool for measuring.
4|Asia, Africa, Europe|India|Australia,Antarctica,South America|are continents, the biggest pieces of land. India is a country inside Asia.
5|gentle, fierce, shy|quietly|proud,honest,clever|describe what someone is like. 'Quietly' describes how something is done.
5|library, museum, school|librarian|hospital,temple,stadium|are places you can go into. A librarian is a person who works in one.
5|flock, herd, swarm|sheep|pack,shoal,litter|are words for a group of animals. A sheep is just one animal in a flock.
5|hexagon, pentagon, octagon|cube|triangle,rectangle,trapezium|are flat shapes with straight sides. A cube is solid: you can pick it up.
""")
ANALOGY = bank("""
1|Puppy is to dog as kitten is to ___|cat|cow,mouse,milk|A puppy is a baby dog, and a kitten is a baby cat.
1|Bird is to nest as dog is to ___|kennel|bone,tail,bark|A nest is a bird's home, and a kennel is a dog's home.
1|Eye is to see as ear is to ___|hear|smell,talk,walk|You see with your eyes, and you hear with your ears.
1|Hand is to glove as foot is to ___|sock|hat,toe,leg|A glove covers your hand, and a sock covers your foot.
2|Pencil is to write as scissors are to ___|cut|draw,sharp,paper|A pencil is a tool for writing, and scissors are a tool for cutting.
2|Cow is to calf as horse is to ___|foal|lamb,cub,stable|A baby cow is a calf, and a baby horse is a foal.
2|Fish is to water as bird is to ___|air|nest,wing,egg|A fish moves through water, and a bird flies through air.
2|Doctor is to hospital as teacher is to ___|school|book,pupil,lesson|A doctor works in a hospital, and a teacher works in a school.
3|Page is to book as petal is to ___|flower|leaf,garden,bee|A page is one part of a book, and a petal is one part of a flower.
3|Author is to story as baker is to ___|bread|oven,flour,shop|An author makes stories, and a baker makes bread.
3|Thermometer is to temperature as clock is to ___|time|hands,wall,morning|A thermometer measures temperature, and a clock measures time.
3|Glove is to hand as helmet is to ___|head|bike,hard,knee|A glove protects your hand, and a helmet protects your head.
4|Petrol is to car as food is to ___|body|kitchen,plate,cook|Petrol gives a car its energy, and food gives your body its energy.
4|Island is to water as oasis is to ___|desert|camel,palm,river|An island is land with water all round it; an oasis is water with desert all round it.
4|Sculptor is to statue as poet is to ___|poem|pen,paper,library|A sculptor makes statues, and a poet makes poems.
4|Drought is to rain as famine is to ___|food|sun,farm,war|A drought is a long time with too little rain; a famine is a long time with too little food.
5|Telescope is to stars as microscope is to ___|germs|lenses,doctors,planets|A telescope helps you see far-off stars; a microscope helps you see tiny germs.
5|Hungry is to eat as exhausted is to ___|rest|run,tired,work|When you are hungry you need to eat; when you are exhausted you need to rest.
5|Chapter is to novel as scene is to ___|play|actor,stage,ticket|A chapter is one part of a novel, and a scene is one part of a play.
5|Orchestra is to conductor as team is to ___|captain|player,stadium,trophy|A conductor leads an orchestra, and a captain leads a team.
""")
SENTENCE = bank("""
1|I drink water when I am ___.|thirsty|sleepy,tall,dirty|Thirsty means your body wants a drink.
1|The sun rises in the ___.|morning|night,evening,midnight|The sun comes up at the start of the day, which is the morning.
1|We use an umbrella when it ___.|rains|sleeps,reads,sings|An umbrella keeps the rain off you.
1|A baby cow is called a ___.|calf|cub,puppy,chick|A calf is a young cow. A cub is a baby lion or bear, a puppy a baby dog, a chick a baby bird.
2|She brushed her teeth ___ going to bed.|before|under,because,between|'Before' tells which came first: brushing, then bed.
2|The box was too heavy, ___ he asked for help.|so|but,or,than|'So' tells what happened because of the first part.
2|I like mangoes ___ I do not like guavas.|but|so,because,if|'But' joins two ideas that go different ways: like and not like.
2|The cat hid ___ the bed.|under|during,since,until|'Under' tells where. 'During', 'since' and 'until' tell about time.
3|He was late ___ he missed the bus.|because|although,unless,or|'Because' gives the reason he was late.
3|If it rains, we ___ play indoors.|will|did,had,was|After 'if it rains', 'will' says what happens next.
3|This puzzle is ___ than the last one.|harder|hard,hardest,more hard|To compare two things, add -er to 'hard'. 'Than' is the clue.
3|Neither of the boys ___ ready.|is|are,am,be|'Neither' means not one and not the other, so it takes 'is', as one person does.
4|___ she was tired, she finished her work.|Although|Because,Unless,Since then|'Although' joins two things you would not expect together: tired, yet she finished.
4|He has lived here ___ three years.|for|since,from,during|'For' goes with a length of time. 'Since' goes with a starting point, like 'since May'.
4|The news ___ very surprising.|was|were,are,have|'News' looks like a plural, but it takes a singular verb.
4|You will not improve ___ you practise.|unless|because,although,while|'Unless' means 'if you do not'.
5|By the time we arrived, the film ___.|had started|has started,was start,starts|The film began before we got there, so use 'had' for the earlier thing.
5|She is one of the ___ students in the class.|most careful|more careful,carefulest,carefully|'Most' compares someone with a whole group. 'Carefulest' is not a word.
5|The team celebrated ___ victory.|its|it's,their's,it|'Its' means belonging to it. 'It's' is short for 'it is'.
5|Each of the players ___ a medal.|receives|receive,are receiving,have received|'Each' means one at a time, so it takes 'receives'.
""")
RHYME = bank("""
1|cat|hat|cup,dog,car|Both end in the sound 'at'.
1|ball|wall|bell,bat,doll|Both end in the sound 'all'.
1|tree|bee|try,toy,two|Both end in the sound 'ee'.
1|sun|bun|bin,sit,sad|Both end in the sound 'un'.
2|cake|lake|kite,cook,cane|Both end in the sound 'ake'.
2|night|kite|knot,nest,neat|Both end in the sound 'ite', even though they are spelled differently.
2|rain|train|ring,ran,roam|Both end in the sound 'ain'.
2|chair|bear|chain,cheer,shore|Both end in the sound 'air'.
3|light|height|eight,late,lift|Both end in the sound 'ite'. 'Eight' has the same letters but a different sound.
3|blue|shoe|blow,glow,bough|Both end in the sound 'oo', even though they are spelled differently.
3|said|bed|paid,maid,side|Both end in the sound 'ed': 'said' is said like 'sed'.
3|phone|known|gone,done,pen|Both end in the sound 'own'. 'Gone' and 'done' look alike but sound different.
4|enough|puff|though,through,bough|Both end in the sound 'uff', even though they are spelled differently.
4|weight|straight|height,sweet,white|Both end in the sound 'ate'. 'Height' looks alike but sounds different.
4|heard|bird|beard,hard,hoard|Both end in the sound 'urd'. 'Beard' looks alike but sounds different.
4|come|drum|home,dome,comb|Both end in the sound 'um'. 'Home' looks alike but sounds different.
5|colonel|kernel|hotel,panel,channel|'Colonel' is said 'ker-nel', so it sounds just like 'kernel'.
5|rough|stuff|cough,dough,plough|Both end in the sound 'uff'. 'Cough' and 'dough' look alike but sound different.
5|sew|go|new,few,chew|'Sew' is said like 'so', so it rhymes with 'go'.
5|queue|few|quiet,quay,cow|'Queue' is said like the letter Q, so it rhymes with 'few'.
""")
# for each, the three wrong words come from the same group, so the letters have to be used
JUMBLE = bank("""
1|an animal: T A C|cat|dog,cow,pig
1|an animal: O C W|cow|cat,hen,rat
1|a colour: D E R|red|tan,sky,jet
1|a body part: G E L|leg|arm,ear,eye
2|a fruit: E A P R|pear|plum,date,kiwi
2|an animal: O I N L|lion|bear,deer,wolf
2|a colour: E U L B|blue|pink,grey,gold
2|in a classroom: K E S D|desk|book,bell,door
3|a fruit: P L E A P|apple|grape,mango,lemon
3|an animal: E S H O R|horse|sheep,zebra,camel
3|in the sky: D U O C L|cloud|storm,comet,plane
3|a place: H C B E A|beach|field,hills,cliff
4|a planet: T H R A E|earth|venus,pluto,comet
4|a vegetable: R A C T R O|carrot|potato,radish,garlic
4|an instrument: A N I P O|piano|flute,sitar,organ
4|an animal: K N O E Y M|monkey|donkey,rabbit,jaguar
5|a season: M U T A N U|autumn|summer,winter,spring
5|a job: T A S I T R|artist|doctor,farmer,banker
5|a planet: T R U N A S|saturn|uranus,plough,meteor
5|a country: N A C D A A|canada|france,brazil,norway
""")
# past tense and plurals
FORM = bank("""
1|One book, two ___|books|bookes,book,booking|Most words just add -s when there is more than one.
1|One box, two ___|boxes|boxs,boxies,box|Words ending in x add -es.
1|One man, two ___|men|mans,mens,manes|'Man' changes its middle letter: man, men.
1|Today I jump. Yesterday I ___.|jumped|jump,jumping,jumps|For something already done, most words add -ed.
2|One child, two ___|children|childs,childrens,childes|'Child' has its own plural: children. It does not just add -s.
2|One baby, two ___|babies|babys,babyes,baby's|A consonant then y: change the y to i and add -es.
2|Today I run. Yesterday I ___.|ran|runned,run,running|'Run' changes its vowel: today I run, yesterday I ran.
2|Today I eat. Yesterday I ___.|ate|eated,eat,eaten|'Eat' does not add -ed: today I eat, yesterday I ate.
3|One leaf, two ___|leaves|leafs,leafes,leave|Change the f to v and add -es.
3|One mouse, two ___|mice|mouses,mices,mouse's|'Mouse' changes completely: one mouse, two mice.
3|Today I bring. Yesterday I ___.|brought|bringed,brang,bring|'Bring' has its own past word: brought.
3|Today I teach. Yesterday I ___.|taught|teached,teach,taughted|'Teach' has its own past word: taught.
4|One knife, two ___|knives|knifes,knifs,knive|Change the f to v and add -s: knife, knives.
4|One tooth, two ___|teeth|tooths,teeths,toothes|'Tooth' changes its middle letters: oo becomes ee.
4|Today I choose. Yesterday I ___.|chose|choosed,chosen,choose|'Choose' drops an o: today I choose, yesterday I chose.
4|I have never ___ a whale.|seen|saw,seed,see|After 'have', use 'seen'. 'Saw' is used without 'have'.
5|One cactus, two ___|cacti|cactis,cactes,cactus's|Cactus comes from Latin: -us changes to -i.
5|One crisis, two ___|crises|crisis',crisies,crisi|Words ending in -is change to -es.
5|The bell has ___ already.|rung|rang,ringed,ring|After 'has', use 'rung'. 'Rang' is used without 'has'.
5|He has ___ ten pages.|written|wrote,writed,writ|After 'has', use 'written'. 'Wrote' is used without 'has'.
""")
COMPOUND = bank("""
1|sun|flower|chair,spoon,shoe
1|rain|bow|desk,fork,sock
1|foot|ball|cup,pen,leaf
1|tooth|brush|lamp,boat,tree
2|star|fish|chair,door,milk
2|class|room|spoon,cloud,grass
2|butter|fly|chalk,brick,sock
2|snow|man|fork,desk,shirt
3|book|mark|soup,leg,sky
3|cup|board|leaf,sun,hill
3|note|book|rain,arm,salt
3|fire|work|chair,milk,nose
4|head|ache|spoon,grass,cloud
4|birth|day|chair,fork,leg
4|key|board|milk,cloud,shirt
4|finger|print|soup,grass,chair
5|water|fall|chair,shirt,pencil
5|thunder|storm|spoon,sock,desk
5|broad|cast|spoon,lamp,sock
5|under|stand|spoon,shoe,cup
""")


def w_opposite(rng, lv): return from_bank(rng, OPPOSITE, lv, 'opp', "Which word means the OPPOSITE of '{}'?", "The opposite of '{0}' is '{1}'. {2}")
def w_meaning(rng, lv): return from_bank(rng, MEANING, lv, 'mean', "Which word means the SAME as '{}'?", "'{0}' and '{1}' mean nearly the same. {2}")
def w_odd(rng, lv):
    _, group, odd, others, note = pick(rng, ODD, lv, 'odd'); members = rng.sample(group.split(', ') + others, 3)
    opts, a = mc(rng, odd, members)
    named = f"{', '.join(members[:-1])} and {members[-1]}"
    return Q("Which word does NOT belong with the others?", opts, a, f"{named[0].upper()}{named[1:]} {note}")
def w_analogy(rng, lv): return from_bank(rng, ANALOGY, lv, 'ana', "{}", "{2} So the word is '{1}'.")
def w_sentence(rng, lv): return from_bank(rng, SENTENCE, lv, 'sen', "Fill the gap:\n{}", "The missing word is '{1}'. {2}")
def w_rhyme(rng, lv): return from_bank(rng, RHYME, lv, 'rhy', "Which word RHYMES with '{}'?", "'{0}' and '{1}' rhyme. {2}")
def w_form(rng, lv): return from_bank(rng, FORM, lv, 'form', "Fill the gap:\n{}", "The right word is '{1}'. {2}")
def w_compound(rng, lv): return from_bank(rng, COMPOUND, lv, 'comp', "Which word joins after '{}' to make a new word?", "{0} + {1} = {0}{1}.")


def w_jumble(rng, lv):
    _, p, ans, wr, _ = pick(rng, JUMBLE, lv, 'jum'); clue, letters = p.split(': ')
    opts, a = mc(rng, ans, wr)
    return Q(f"Unscramble the letters to make {clue}:\n{letters}", opts, a, f"{'-'.join(ans.upper())} spells '{ans}'. It uses each of the letters {letters} once.")


# groups share more starting letters as the level rises
ABC = {1: ['apple ball cat dog egg fish goat hat ink jug kite lion'],
       2: ['moon net owl pig queen rat sun top van web yak zebra', 'ant bus cup doll ear fan gum hen igloo jam king leg'],
       3: ['bag bed bin box bus', 'sad sea sit sob sun', 'cap cent city cold cub'],
       4: ['plan plate play please plum', 'stamp star steam stick stop', 'brain branch brave bread brick'],
       5: ['contain contest content continue contract', 'present presume pretend prevent preview', 'interest interval internet interpret interrupt']}


def abc_why(order, first):
    """Name the letter that decides between the answer and its closest rival."""
    x, y = order[:2] if first else order[-2:]
    k = next((i for i, (p, q) in enumerate(zip(x, y)) if p != q), min(len(x), len(y)))
    if k == len(x): how = f"'{x}' is the start of '{y}', and the shorter word comes first."
    else: how = (f"both start with '{x[:k]}', then " if k else "") + f"'{x[k]}' comes before '{y[k]}' in the alphabet."
    return f"In ABC order: {', '.join(order)}. Look at '{x}' and '{y}': {how}"


def w_abc(rng, lv):
    words = rng.sample(rng.choice(ABC[lv]).split(), 4); first = lv < 3 or rng.random() < .5
    ans = sorted(words)[0 if first else -1]
    opts, a = mc(rng, ans, [w for w in words if w != ans])
    return Q(f"Which word comes {'FIRST' if first else 'LAST'} in a dictionary?", opts, a, abc_why(sorted(words), first))


# ---------- Memory: shown, then hidden ----------
THINGS = ['🍎', '🚗', '🐶', '⚽', '🌙', '🎈', '🐟', '🌳', '🎁', '🔑', '🦋', '🍌', '⭐', '🏠', '✏️', '🐘', '🚀', '🧢']
DOTS = ['🔴', '🔵', '🟢', '🟡', '🟣', '🟠']
ORDINAL = ['1st', '2nd', '3rd', '4th', '5th', '6th', '7th']


def flash(q, shown, secs):
    q.flash, q.secs = shown, secs; return q


def row(rng, lv): return rng.sample(THINGS, 2 + lv)  # 3 pictures at level 1, 7 at level 5


def m_gone(rng, lv):
    seq = row(rng, lv); gone = rng.choice([t for t in THINGS if t not in seq])
    opts, a = mc(rng, gone, rng.sample(seq, 3))
    return flash(Q("Which picture was NOT there?", opts, a, f"You saw {' '.join(seq)}. {gone} was not in it."), ' '.join(seq), 3 + lv)


def m_place(rng, lv):
    seq = row(rng, max(2, lv)); k = rng.randrange(len(seq))
    opts, a = mc(rng, seq[k], rng.sample([t for t in seq if t != seq[k]], 3))
    return flash(Q(f"Which picture was {ORDINAL[k]} from the left?", opts, a, f"You saw {' '.join(seq)}. Counting from the left, the {ORDINAL[k]} one is {seq[k]}."), ' '.join(seq), 3 + lv)


def m_after(rng, lv):
    seq = row(rng, max(2, lv)); k = rng.randrange(len(seq) - 1)
    opts, a = mc(rng, seq[k + 1], rng.sample([t for t in seq if t not in (seq[k], seq[k + 1])], 2) + [rng.choice([t for t in THINGS if t not in seq])])
    return flash(Q(f"Which picture came just AFTER {seq[k]}?", opts, a, f"You saw {' '.join(seq)}. {seq[k + 1]} comes right after {seq[k]}."), ' '.join(seq), 3 + lv)


def digits(rng, n):
    d = rng.sample('123456789', n); return ''.join(d)


def swaps(rng, s):
    """Numbers that look like s: two digits swapped, or one digit changed."""
    out = []
    for i in range(len(s) - 1): out.append(s[:i] + s[i + 1] + s[i] + s[i + 2:])
    for i in range(len(s)): out.append(s[:i] + str(int(s[i]) % 9 + 1) + s[i + 1:])
    rng.shuffle(out); return [x for x in dict.fromkeys(out) if x != s]


def m_number(rng, lv):
    s = digits(rng, 2 + lv)
    opts, a = mc(rng, s, swaps(rng, s))
    return flash(Q("Which number did you see?", opts, a, f"The number was {s}."), s, 2 + lv // 2)


def m_backwards(rng, lv):
    s = digits(rng, [2, 3, 3, 4, 5][lv - 1]); r = s[::-1]
    opts, a = mc(rng, r, [s] + swaps(rng, r))
    return flash(Q("Say the digits BACKWARDS. Which is it?", opts, a, f"You saw {s}. Backwards it is {r}."), ' '.join(s), 3)


def m_colours(rng, lv):
    n = 4 + lv * 2; cols = rng.sample(DOTS, min(2 + (lv + 1) // 2, 5)); grid = [rng.choice(cols) for _ in range(n)]
    want = rng.choice(grid); ans = grid.count(want)
    opts, a = mc(rng, ans, nums_near(rng, ans))
    shown = '\n'.join(' '.join(grid[i:i + 4]) for i in range(0, n, 4))
    return flash(Q(f"How many {want} did you see?", opts, a, f"You saw {' '.join(grid)}. {ans} of them are {want}."), shown, 3 + lv)


# ---------- Concentration: everything stays on screen ----------
ALIKE = [('🐟', '🐢'), ('🍎', '🍌'), ('🌙', '⭐'), ('🐱', '🐶'), ('🌲', '🌸'), ('🚗', '🚌')]  # clearly different pairs: 6-year-olds miscounted look-alikes


def c_count(rng, lv):
    target, other = rng.choice(ALIKE); n = 10 + lv * 6; ans = rng.randint(3, 3 + lv * 2)
    cells = [target] * ans + [other] * (n - ans); rng.shuffle(cells)
    opts, a = mc(rng, ans, nums_near(rng, ans))
    grid = '\n'.join(' '.join(cells[i:i + 6]) for i in range(0, n, 6))
    rows = ' + '.join(str(cells[i:i + 6].count(target)) for i in range(0, n, 6))
    return Q(f"How many {target} can you find?\n{grid}", opts, a, f"Count one row at a time and add: {rows} = {ans}.")


def c_match(rng, lv):
    abc = 'bdpq' if lv >= 3 else 'ABEFKMNT'; s = ''.join(rng.choice(abc) for _ in range(2 + lv))
    wrong = []
    while len(wrong) < 3:
        i = rng.randrange(len(s)); w = s[:i] + rng.choice([x for x in abc if x != s[i]]) + s[i + 1:]
        if w not in wrong and w != s: wrong.append(w)
    opts, a = mc(rng, s, wrong)
    return Q(f"Find the one that is EXACTLY the same as:\n{s}", opts, a, f"Read it one letter at a time: {' - '.join(s)}. Each of the other choices has one letter changed.")


def c_letter(rng, lv):
    target, others = ('b', 'dpq') if lv >= 3 else ('A', 'HVKM'); n = 8 + lv * 5; ans = rng.randint(2, 2 + lv * 2)
    cells = [target] * ans + [rng.choice(others) for _ in range(n - ans)]; rng.shuffle(cells)
    opts, a = mc(rng, ans, nums_near(rng, ans))
    return Q(f"How many times do you see the letter {target}?\n{' '.join(cells)}", opts, a, f"{target} appears {ans} times. Put a finger on each one as you count, so none is counted twice.")


def c_steps(rng, lv):
    x = start = rng.randint(3, 9); steps = [f"Start with {x}."]
    for _ in range(1 + (lv + 1) // 2):
        op = rng.choice(['add', 'take'] + (['double'] if lv >= 4 and x <= 20 else []))
        if op == 'add': d = rng.randint(1, 2 + lv); x += d; steps.append(f"Add {d}.")
        elif op == 'take' and x > 1: d = rng.randint(1, min(x - 1, 2 + lv)); x -= d; steps.append(f"Take away {d}.")
        elif op == 'double': x *= 2; steps.append("Double it.")
    opts, a = mc(rng, x, nums_near(rng, x))
    shown = '\n'.join(steps)
    return flash(Q("What number did you end with?", opts, a, "The steps were: " + ' '.join(steps) + f" The answer is {x}."), shown, 3 + len(steps))


POOLS = {'Verbal': [w_opposite, w_meaning, w_odd, w_analogy, w_sentence, w_jumble, w_abc, w_rhyme, w_form, w_compound],
         'Memory & Concentration': [m_gone, m_place, m_after, m_number, m_backwards, m_colours, c_count, c_match, c_letter, c_steps]}
