"""What the narrator says in the two narrated films, a paragraph a line. Every fact was read at its source on 2026-12-26:
subway: New York sank more than 2,500 retired cars, 2001-2010, off Delaware, New Jersey, Maryland, Virginia, South Carolina
        and Georgia; mussels, then black sea bass (zmescience.com "subway cars reef", quoting Delaware's reef manager; whyy.org).
ear:    A. Wang, "An Industrial-Strength Audio Search Algorithm" (2003): spectrogram peaks, "constellation maps", pairs of
        peaks hashed with the time between them, a match = many pairs at one offset. 2580, 30 seconds, the text back:
        the UK launch, August 2002 (stereonet.com's history of Shazam)."""
import json, sys
SUBWAY = ["What if fish took the subway?", "They already do.",
          "In 2001, New York started pushing its old subway cars into the Atlantic Ocean. More than twenty five hundred of them. On purpose.",
          "The bottom out there is mostly bare sand. And a subway car is basically a building, with a lot of windows.",
          "So mussels covered the walls. Black sea bass moved in. And the whole train filled up again.",
          "It's the only line in the city that's never delayed."]
EAR = ["How does your phone know what song this is?", "It doesn't know the words. It has no idea what a guitar is.",
       "It listens for a few seconds, keeps only the loudest points, and throws the rest of the room away.",
       "What's left looks like stars. The people who invented it really called it a constellation map.",
       "Then it joins the stars in pairs. Two notes, and the time between them. That's a fingerprint.",
       "Every song it knows has its own sky. Your phone looks for the one where all the pairs line up.",
       "In 2002, in Britain, you had to call it. You dialed two, five, eight, zero, held your phone up to the speaker, and thirty seconds later, it hung up and texted you the name.",
       "So, what's this one?"]
READ = dict(subway=SUBWAY, ear=EAR)
# the subway film's second cut has a map in it (2,580 cars off New Jersey, Delaware, Maryland, Virginia, South Carolina and Georgia: atlasobscura.com, "Sea Trains")
MAP = ["Put them on a map, and you get one line. New Jersey, all the way to Georgia."]
# the subway to Staten Island (city.py): the R ends in Bay Ridge; the tunnel was to be 10,400 feet; work began 14 April 1923, about 150 feet were dug, it stopped in 1925 after the
# mayor (Hylan) and the governor (Smith) fought over it, and it lies under Owl's Head Park still (en.wikipedia.org, "Staten Island Tunnel"; heyridge.com, "The Time They (Almost) Built a Subway to Staten Island")
STATEN = ["What if the subway went to Staten Island?", "The R already goes to Bay Ridge. So keep going.", "Two miles, under the bay, straight to the ferry.",
          "In 1923, the city actually started digging.", "They got a hundred and fifty feet.", "Then the mayor and the governor got into a fight, and it stopped.", "The tunnel is still down there. Which makes you wonder."]
SETS = dict(map=MAP, staten=STATEN)
if __name__ == '__main__': json.dump([[p] for k in sys.argv[2:] if k in SETS for p in SETS[k]] or [[p] for k in ('subway', 'ear') for p in READ[k]], open(sys.argv[1], 'w'))
