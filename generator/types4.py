"""Feelings & Friends: social-emotional reasoning (reading feelings, best response, other people's beliefs, intent, calm-down order).
Practice of the skill, not a proven EQ booster. Every option is something a kind child might say; only one is best, and the 'why' doubles as a talking point for the parent."""
import itertools
from make_sheets import Q, mc, NAMES

LABEL = {'e_feeling': 'Reading feelings', 'e_response': 'Best response', 'e_belief': 'Where will they look?', 'e_intent': 'Accident or on purpose?', 'e_order': 'Calm-down steps'}


def pick(rng, bank, lv, key):
    """One scenario per sheet: remembers what this sheet already used on the rng itself (no shared state between sheets)."""
    used = rng.__dict__.setdefault('_used', set())
    pool = [b for b in bank if b[0] <= lv]; free = [b for b in pool if (key, b[1]) not in used] or pool
    b = rng.choice(free); used.add((key, b[1])); return b


FEEL = [
    (1, "{n}'s ice cream fell on the ground. {n} stares at it with watery eyes.", 'Sad', ['Excited', 'Proud', 'Sleepy'], "The watery eyes and the fallen ice cream show {n} feels sad."),
    (1, "{n} jumped up and down and hugged the shiny trophy.", 'Proud and happy', ['Scared and shaky', 'Bored and tired', 'Sad and alone'], "Jumping and hugging the trophy shows {n} is proud and happy."),
    (1, "{n} heard a loud bang in the dark, hid behind the sofa and began to shake.", 'Scared', ['Silly', 'Proud', 'Hungry'], "Hiding and shaking are signs of fear."),
    (2, "{n} studied hard but got a low mark. {n} looks down and says nothing.", 'Disappointed', ['Jealous', 'Bored', 'Surprised'], "{n} worked hard and hoped for more, so the quiet, low look means disappointed."),
    (2, "Everyone laughed when {n} tripped in class. {n}'s cheeks went red and {n} looked at the floor.", 'Embarrassed', ['Proud', 'Bored', 'Excited'], "Red cheeks and looking away when others laugh show embarrassment."),
    (2, "{n}'s friend got a brand new bike. {n} says \"It's not fair\" and turns away.", 'Jealous', ['Grateful', 'Relieved', 'Proud'], "Wanting what a friend has and saying it's not fair is jealousy."),
    (2, "{n} waited at the school gate and the car was very late. When it finally came, {n} let out a big breath and smiled.", 'Relieved', ['Angry', 'Bored', 'Disappointed'], "A big breath and a smile after worrying means relief."),
    (3, "{n} won the race, but {n}'s best friend came last and is crying.", 'Happy about winning and sorry for the friend', ['Only proud, with no room for any other feeling', 'Only sad, with no room for any other feeling', 'Angry that there was a race at all today'], "People can feel two things at once: glad about winning and sorry for a friend."),
    (3, "{n} is moving to a new school tomorrow and keeps checking the new bag.", 'Excited and a little nervous', ['Only excited, with nothing else at all', 'Only worried, with nothing else at all', 'Bored and not caring about it'], "New things often bring excitement and nerves together."),
    (3, "{n} said sorry after a fight. The friend said \"okay\" very quietly. {n} still frowns.", 'Unsure if the friend has really forgiven', ['Sure that everything is perfect again now', 'Angry at the friend for speaking so quietly', 'Proud of winning the fight with the friend'], "A quiet 'okay' doesn't tell {n} if the friend is truly fine, so {n} feels unsure."),
]
RESP = [
    (1, "{n} is crying because their pet fish died.", "That's so sad. I'm here with you if you want to talk.", ["It's only a little fish, so we can go and buy a new one tomorrow.", "Stop crying now, because you are making everyone around you feel bad.", "Let's play my new game so you can forget about it."], "First show you noticed the feeling. Fixing or distracting too early can feel like not being listened to."),
    (1, "A new child sits alone at lunch and keeps looking at the floor.", "Go over, say hello and ask if they want to sit with you.", ["Wait for the teacher to say which table the new child should join.", "Ask your friends if they think the new child seems a bit odd to them.", "Smile from across the room and then look the other way, just in case."], "A small, friendly step toward the child is kinder than waiting or talking about them."),
    (1, "You spilled paint on a friend's drawing by mistake.", "Say sorry at once, tell the truth and offer to fix it.", ["Move the paint pot away and hope that nobody notices it.", "Say it must have been the wind from the open window.", "Say it was only an accident and then go off to play."], "Owning a mistake and offering to repair it keeps trust."),
    (1, "You and {n} both want the same swing.", "Take turns, and choose who goes first with a coin toss.", ["The older child always goes first, as that is the rule.", "Whoever runs there faster keeps it for the whole break.", "Ask the teacher to pick the child she likes the best."], "A fair way is one both children agree to before they know who wins."),
    (2, "{n} lost the match and throws the ball down angrily. You are on the same team.", "Wait a moment, then say \"That was hard. Want a short break?\"", ["Shout \"It's only a game, so please calm down right now!\"", "Tell the others the match was lost because of {n}'s errors.", "Pick up the ball and start a brand new game with everyone right away."], "Giving space and naming the feeling helps anger settle; telling someone to calm down rarely does."),
    (2, "{n} is nervous about reading aloud tomorrow.", "\"It's normal to feel nervous. Want to practise with me once?\"", ["\"Don't be silly, there is nothing to be nervous about.\"", "\"Just try not to think about it at all until tomorrow.\"", "\"Tell the teacher you feel ill and stay home from school.\""], "Saying the nerves are normal and offering help works better than denying or avoiding the feeling."),
    (2, "{n} says \"Nobody likes me.\"", "\"That sounds really lonely. What happened today?\"", ["\"That's not true, so please stop saying it, okay?\"", "\"Everyone has bad days, and you are not special.\"", "\"Let's go and buy you something nice from the shop.\""], "Listening to what happened shows you care. Arguing or buying a treat skips the feeling."),
    (3, "{n} is upset because the other children did not pick {n} for the team. What is the best FIRST thing to do?", "Listen and say you understand why that hurts.", ["Tell {n} they will surely be picked next time round.", "Offer to ask the captain to pick {n} right now.", "Tell {n} about a time you were not picked either."], "All four are kind, but listening comes first. Reassuring, fixing and talking about yourself come after {n} feels heard."),
    (3, "You promised to go to {n}'s party. Then you are invited to a bigger party on the same day. What is the most honest and kind choice?", "Keep your promise to {n} and tell the other friend you have plans.", ["Go to the bigger party and tell {n} you are not feeling very well.", "Go to both parties and arrive a bit late to each one of them.", "Wait until the last minute and see which one looks more fun."], "A promise matters, and telling the truth keeps both friends' trust."),
    (3, "You see two friends arguing. One says \"He took my ball!\" and the other says \"She pushed me first!\" What should a fair helper do first?", "Let each one speak without being cut off, then ask what they need.", ["Decide who started it and make that child say sorry to the other.", "Take the ball away from both children until they have calmed down.", "Tell them both to stop and to go and play something else instead."], "To be fair you must hear both sides before deciding anything."),
]
INTENT = [
    (1, "{n} reached for a pencil and bumped Ria's block tower with an elbow. The tower fell. Ria says \"You did that on purpose!\"", "It was an accident, so {n} should say sorry and help rebuild.", ["It was on purpose, because the tower fell down in the end.", "It does not matter why it fell, only that the tower fell.", "Ria is making it up so that {n} gets into trouble."], "Bumping while reaching for something else is an accident. Say sorry and help, even though it was not meant."),
    (1, "{n} saw Ria's drawing, smiled and said \"I love the colours.\" Ria frowned and thought {n} was laughing at it.", "{n} meant to be kind, so Ria simply misunderstood the words.", ["{n} was being mean on purpose and hid it with a very big smile.", "{n} did not even look at the drawing at all before speaking up.", "Ria's drawing must be bad, because Ria felt unhappy."], "What someone means and how we hear it can differ. Ask what they meant before getting upset."),
    (2, "{n} said \"You can't play with us\" to Ria. Later {n} told the teacher it was because the game had too many players, but {n} did not say so at the time.", "{n}'s words still hurt, so {n} should explain kindly and say sorry.", ["{n} did nothing wrong at all, because {n} had a really good reason for it.", "Ria should not feel hurt at all, since it was only about the game of tag.", "{n} was surely being mean on purpose and wanted to upset Ria today."], "A good reason does not take away the hurt. Explaining kindly at the time would have helped."),
    (2, "{n} was late to give back a borrowed book because a family trip came up. The friend is upset.", "The friend can be upset, so {n} should say sorry and return it soon.", ["{n} should tell the friend that it is silly to be upset about a book.", "{n} should act as if the book was never borrowed in the first place.", "{n} should keep the book because the family trip mattered more."], "Feelings are real even when the reason was fair."),
    (3, "{n} laughed when a classmate dropped a tray. Then {n} saw the classmate's face, stopped laughing and went to help.", "Laughing hurt, and stopping to help was a good way to put it right.", ["Laughing was fine, so there was no need to go over and help afterwards.", "It is too late to help once you have laughed, so just stay away.", "{n} should pretend that nothing happened and look the other way."], "We all slip sometimes. Noticing and putting it right matters."),
]
ORDERS = [
    ("You feel very angry.", ["Take three slow breaths.", "Say how you feel in a calm voice.", "Decide what to do to put it right."]),
    ("You feel nervous about a test.", ["Notice your tight tummy and say \"I am nervous\".", "Think of one small thing that could help.", "Do that one small thing."]),
    ("You and a friend disagree.", ["Listen to what your friend says.", "Say what you need.", "Agree on a plan that is fair for both."]),
]


def e_feeling(rng, lv):
    _, scene, ans, wr, why = pick(rng, FEEL, lv, 'feel'); n = rng.choice(NAMES)
    opts, a = mc(rng, ans, wr)
    return Q(f"{scene.format(n=n)}\nHow does {n} most likely feel?", opts, a, why.format(n=n) + " Talk about it: when did you last feel like this?")


def e_response(rng, lv):
    _, scene, ans, wr, why = pick(rng, RESP, lv, 'resp'); n = rng.choice(NAMES)
    opts, a = mc(rng, ans.format(n=n), [w.format(n=n) for w in wr])
    ask = scene.format(n=n) if scene.rstrip().endswith('?') else scene.format(n=n) + "\nWhich is the BEST thing to do or say?"
    return Q(ask, opts, a, why.format(n=n) + " Talk about it: what would you say?")


def e_intent(rng, lv):
    _, scene, ans, wr, why = pick(rng, INTENT, lv, 'intent'); n = rng.choice(NAMES)
    opts, a = mc(rng, ans.format(n=n), [w.format(n=n) for w in wr])
    return Q(f"{scene.format(n=n)}\nWhich is most likely true?", opts, a, why.format(n=n) + " Talk about it: has this ever happened to you?")


def e_belief(rng, lv):
    a_, b_ = rng.sample(NAMES, 2); thing = rng.choice(['ball', 'book', 'chocolate bar', 'pencil case', 'toy car'])
    places = rng.sample(['red box', 'blue box', 'green box', 'toy cupboard', 'school bag', 'bottom drawer'], 4)
    watch = lv >= 2 and rng.random() < .5; two = lv >= 3 and not watch
    s = f"{a_} puts the {thing} in the {places[0]} and goes out to play. "
    if watch: s += f"While {a_} watches through the window, {b_} moves the {thing} to the {places[1]}. {a_} comes back in."; ans, why = places[1], f"{a_} saw the move, so {a_} knows it is in the {places[1]}."
    elif two: s += f"While {a_} is out, {b_} moves the {thing} to the {places[1]}, and later {b_}'s sister moves it to the {places[2]}. {a_} comes back in."; ans, why = places[0], f"{a_} did not see either move, so {a_} still believes the {thing} is in the {places[0]}."
    else: s += f"While {a_} is out, {b_} moves the {thing} to the {places[1]}. {a_} comes back in."; ans, why = places[0], f"{a_} did not see the move, so {a_} still thinks it is in the {places[0]}."
    opts, a = mc(rng, ans, [p for p in places if p != ans])
    return Q(f"{s}\nWhere will {a_} look FIRST for the {thing}?", opts, a, why + " Talk about it: what we believe can differ from what is true.")


def e_order(rng, lv):
    sit, steps = rng.choice(ORDERS); idx = rng.sample(range(3), 3)  # idx[k] = which real step is shown under letter k
    letters = 'ABC'; correct = ', '.join(letters[idx.index(i)] for i in range(3))
    perms = [', '.join(p) for p in itertools.permutations(letters)]; wr = [p for p in perms if p != correct]; rng.shuffle(wr)
    opts, a = mc(rng, correct, wr)
    txt = f"{sit} Here are three steps:\n" + "\n".join(f"{letters[k]}: {steps[idx[k]]}" for k in range(3)) + "\nWhich order works best?"
    return Q(txt, opts, a, "Calm your body first, then name the feeling or listen, then decide what to do: " + " then ".join(f"{letters[idx.index(i)]}" for i in range(3)) + ". Talk about it: which step is hardest for you?")


POOL = [e_feeling, e_feeling, e_response, e_response, e_belief, e_belief, e_intent, e_order, e_feeling, e_response]
