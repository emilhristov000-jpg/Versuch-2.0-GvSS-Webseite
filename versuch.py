from init import *
from py_Folder.slq import *

with app.app_context():

    print(allesuchen(User,["mail","Klassen"],["123@a.com","10A"],["name","rolle"]))



    """fächer = ["Mathe","Deutsch","English","BWL","DVA","Physik"]
    findefächer = allesuchen(Fach,["fachname","schülerid"],["Mathe","dec51f0e-357a-4e51-b336-d7624b0184db"])
    print(findefächer)
    if len(findefächer)==0:
        falsch = fach_erstellung("Mathe","dec51f0e-357a-4e51-b336-d7624b0184db")
        print("falsch fach erstellung liegt falsch")"""

    """fachsuche = allesuchen(Fach,["fachname","schülerid"],["Mathe","dec51f0e-357a-4e51-b336-d7624b0184db"])
    print([fache.erreichbarkeitstage for fache in fachsuche])
        

    #afvafa= fach_erstellung("Mathe","27d7c819-918e-4546-8923-cdc9637c6706")

#print(afvafa)"""

