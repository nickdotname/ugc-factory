"""Real New York neighbourhoods for `nycfeel` (studio/nycfeel_video.py): what each looks like, what runs there, what
its signs say. Pure Python (no Blender); nycfeel_video.py hands a neighbourhood's row to studio/planet/nycgta.py in
the plan, and the city kit builds the street from it (building kinds, street blades, the el's line, the station's sign,
the shop names and the language they are in).

Dylan, 2026-12-17: "Bruh is Greenpoint even the Bronx tho?" Every name here was checked against the borough it is in:
the lines are the ones that really stop there, the stations are real stations of that line, and the els run over the
street named. tests/test_nycfeel_places.py checks the table against BORO_LINES and STATION_LINES.

A row: name (the area card), boro, kinds (building kinds, repeats = odds: brownstone, tenement, prewar, low, office),
avenues and sides (street blades for the long street and the side streets), cross (named cross streets, or None for
numbered ones in the borough's own style), stations [(name, line)], el (street, line) where an elevated line runs over a
street of the neighbourhood, shops (shop sign words, in the neighbourhood's languages), park (park names for the park
scene), scenes (the nycgta scenes that are true here), says (how a caption writes it).
"""

# The MTA's line colours (bullets on station signs and the el's cars).
LINE_COL = {
    '1': (238, 53, 46), '2': (238, 53, 46), '3': (238, 53, 46), '4': (0, 147, 60), '5': (0, 147, 60), '6': (0, 147, 60),
    '7': (185, 51, 173), 'A': (0, 57, 166), 'C': (0, 57, 166), 'E': (0, 57, 166), 'B': (255, 99, 25), 'D': (255, 99, 25),
    'F': (255, 99, 25), 'M': (255, 99, 25), 'G': (108, 190, 69), 'J': (153, 102, 51), 'Z': (153, 102, 51),
    'L': (167, 169, 172), 'N': (252, 204, 10), 'Q': (252, 204, 10), 'R': (252, 204, 10), 'W': (252, 204, 10),
    'S': (128, 129, 131), 'SIR': (0, 57, 166),
}
# The lines that run in each borough (the G never enters Manhattan, the 7 never reaches Brooklyn, the Bronx has only the
# 1, 2, 4, 5, 6, B and D, and Staten Island only its railway).
BORO_LINES = {
    'manhattan': set('1234567') | set('ABCDEFMNQRWJZL') | {'S'},
    'brooklyn': set('2345') | set('ACFGBDNQRJMZL') | {'S'},
    'queens': {'7', 'E', 'F', 'M', 'R', 'G', 'N', 'W', 'A', 'J', 'Z', 'L', 'S'},
    'bronx': {'1', '2', '4', '5', '6', 'B', 'D'},
    'staten': {'SIR'},
}

H = {}


def hood(key, name, boro, kinds, avenues, sides, stations, shops, scenes, el=None, park=(), cross=None, says=None, lang='en'):
    H[key] = dict(key=key, name=name, boro=boro, kinds=list(kinds), avenues=list(avenues), sides=list(sides), cross=list(cross) if cross else None,
                  stations=[tuple(s) for s in stations], el=tuple(el) if el else None, shops=list(shops), park=list(park), scenes=list(scenes),
                  says=says or name.lower().replace('the ', ''), lang=lang)


STREET = ['bodega', 'counter', 'stoop', 'pizza', 'laundromat', 'diner', 'roof', 'avenue', 'block']   # most neighbourhoods have these

# ------------------------------------------------------------------------------------------------------------ Brooklyn
hood('greenpoint', 'GREENPOINT', 'brooklyn', ['tenement', 'low', 'low', 'tenement', 'brownstone'], ['MANHATTAN AV', 'MCGUINNESS BLVD', 'FRANKLIN ST'],
     ['NASSAU AV', 'NORMAN AV', 'GREENPOINT AV', 'KENT ST', 'INDIA ST', 'DRIGGS AV'], [('GREENPOINT AV', 'G'), ('NASSAU AV', 'G')],
     ['PIEKARNIA', 'DELIKATESY', 'APTEKA', 'KANTOR', 'DELI GROCERY', 'LAUNDROMAT', 'PIZZA', 'BAR'], STREET + ['park', 'platform'],
     park=['MCGOLRICK PARK', 'MCCARREN PARK'], cross=['NORMAN AV', 'MESEROLE AV', 'NASSAU AV', 'DRIGGS AV', 'GREENPOINT AV', 'KENT ST'], lang='pl')
hood('williamsburg', 'WILLIAMSBURG', 'brooklyn', ['tenement', 'low', 'prewar', 'tenement'], ['BEDFORD AV', 'DRIGGS AV', 'GRAND ST', 'METROPOLITAN AV', 'BROADWAY'],
     ['N 7 ST', 'S 4 ST', 'HAVEMEYER ST', 'HOPE ST', 'N 6 ST'], [('BEDFORD AV', 'L'), ('LORIMER ST', 'L'), ('MARCY AV', 'J'), ('HEWES ST', 'J'), ('METROPOLITAN AV', 'G')],
     ['BAR', 'RECORDS', 'COFFEE', 'BAKERY', 'VINTAGE', 'DELI GROCERY', 'TACOS', 'PIZZA'], STREET + ['el', 'train', 'platform', 'park'], el=('BROADWAY', 'J'),
     park=['MCCARREN PARK', 'DOMINO PARK'], cross=['N 7 ST', 'N 6 ST', 'N 5 ST', 'GRAND ST', 'S 1 ST', 'S 2 ST'])
hood('bushwick', 'BUSHWICK', 'brooklyn', ['tenement', 'low', 'tenement', 'low', 'prewar'], ['KNICKERBOCKER AV', 'MYRTLE AV', 'WYCKOFF AV', 'BROADWAY', 'IRVING AV'],
     ['TROUTMAN ST', 'STARR ST', 'HARMAN ST', 'JEFFERSON ST', 'DEKALB AV', 'GATES AV', 'HALSEY ST'],
     [('JEFFERSON ST', 'L'), ('DEKALB AV', 'L'), ('MYRTLE-WYCKOFF AVS', 'L'), ('KNICKERBOCKER AV', 'M'), ('CENTRAL AV', 'M'), ('KOSCIUSZKO ST', 'J'), ('GATES AV', 'J')],
     ['FARMACIA', 'CARNICERIA', 'PANADERIA', 'LAVANDERIA', 'UNISEX SALON', 'ENVIOS', 'DELI GROCERY', '99c & UP', 'CUCHIFRITOS'],
     STREET + ['el', 'train', 'platform', 'court', 'park'], el=('MYRTLE AV', 'M'), park=['MARIA HERNANDEZ PARK', 'IRVING SQUARE PARK'],
     cross=['TROUTMAN ST', 'STARR ST', 'SUYDAM ST', 'HIMROD ST', 'HARMAN ST', 'GREENE AV'], lang='es')
hood('bedstuy', 'BED-STUY', 'brooklyn', ['brownstone', 'brownstone', 'brownstone', 'tenement'], ['FULTON ST', 'NOSTRAND AV', 'MALCOLM X BLVD', 'LEWIS AV', 'TOMPKINS AV'],
     ['MACON ST', 'HALSEY ST', 'HANCOCK ST', 'JEFFERSON AV', 'MACDONOUGH ST', 'DECATUR ST'],
     [('KINGSTON-THROOP AVS', 'C'), ('UTICA AV', 'A'), ('BEDFORD-NOSTRAND AVS', 'G'), ('MYRTLE-WILLOUGHBY AVS', 'G')],
     ['DELI GROCERY', 'FISH FRY', 'BARBER SHOP', 'BEAUTY SUPPLY', 'JERK CHICKEN', 'LAUNDROMAT', 'CHINESE FOOD', 'BAKERY'], STREET + ['platform', 'court', 'park'],
     park=['HERBERT VON KING PARK', 'FULTON PARK'], cross=['MACON ST', 'MACDONOUGH ST', 'DECATUR ST', 'BAINBRIDGE ST', 'CHAUNCEY ST', 'HALSEY ST'], says='bed-stuy')
hood('crownheights', 'CROWN HEIGHTS', 'brooklyn', ['brownstone', 'prewar', 'brownstone', 'tenement'], ['EASTERN PKWY', 'NOSTRAND AV', 'FRANKLIN AV', 'KINGSTON AV', 'UTICA AV', 'ROGERS AV'],
     ['ST JOHNS PL', 'LINCOLN PL', 'STERLING PL', 'PARK PL', 'PROSPECT PL', 'PRESIDENT ST', 'CARROLL ST'],
     [('KINGSTON AV', '3'), ('NOSTRAND AV', '3'), ('CROWN HTS-UTICA AV', '4'), ('PRESIDENT ST', '2'), ('STERLING ST', '5'), ('PARK PL', 'S'), ('BOTANIC GARDEN', 'S')],
     ['ROTI SHOP', 'JERK CHICKEN', 'PATTIES', 'BAKERY', 'BEAUTY SUPPLY', 'TAILOR', 'DELI GROCERY', 'BARBER SHOP'], STREET + ['platform', 'court', 'park'],
     park=['BROWER PARK', 'LINCOLN TERRACE PARK'], cross=['PARK PL', 'STERLING PL', 'ST JOHNS PL', 'LINCOLN PL', 'PRESIDENT ST', 'UNION ST'])
hood('flatbush', 'FLATBUSH', 'brooklyn', ['prewar', 'low', 'prewar', 'tenement'], ['FLATBUSH AV', 'CHURCH AV', 'NOSTRAND AV', 'CORTELYOU RD', 'CONEY ISLAND AV'],
     ['ERASMUS ST', 'LINDEN BLVD', 'CATON AV', 'BEVERLEY RD', 'NEWKIRK AV', 'REGENT PL'],
     [('CHURCH AV', '2'), ('BEVERLY RD', '5'), ('NEWKIRK AV', '2'), ('FLATBUSH AV', '5'), ('CORTELYOU RD', 'Q'), ('PARKSIDE AV', 'Q')],
     ['ROTI SHOP', 'BAKERY', 'MONEY TRANSFER', 'BEAUTY SUPPLY', 'CELL PHONES', '99c & UP', 'JERK CHICKEN', 'RECORDS'], STREET + ['platform', 'court', 'park'],
     park=['THE PARADE GROUND', 'PROSPECT PARK'], cross=['SNYDER AV', 'TILDEN AV', 'BEVERLEY RD', 'CORTELYOU RD', 'DORCHESTER RD', 'DITMAS AV'])
hood('dumbo', 'DUMBO', 'brooklyn', ['prewar', 'office', 'prewar'], ['WATER ST', 'FRONT ST', 'JAY ST'], ['WASHINGTON ST', 'MAIN ST', 'PLYMOUTH ST', 'ADAMS ST', 'PEARL ST'],
     [('YORK ST', 'F'), ('HIGH ST', 'A')], ['COFFEE', 'BOOKS', 'GALLERY', 'PIZZA', 'ICE CREAM', 'WINE'], ['bridge', 'roof', 'pizza', 'diner', 'avenue', 'platform', 'park'],
     park=['BROOKLYN BRIDGE PARK'], cross=['WASHINGTON ST', 'MAIN ST', 'ADAMS ST', 'PEARL ST', 'ANCHORAGE PL', 'DOCK ST'])
hood('heights', 'BROOKLYN HEIGHTS', 'brooklyn', ['brownstone', 'brownstone', 'prewar'], ['MONTAGUE ST', 'HENRY ST', 'HICKS ST'], ['ORANGE ST', 'PIERREPONT ST', 'CRANBERRY ST', 'PINEAPPLE ST', 'REMSEN ST'],
     [('CLARK ST', '2'), ('BOROUGH HALL', '4'), ('COURT ST', 'R')], ['CAFE', 'BOOKS', 'WINE', 'PIZZA', 'DELI', 'FLORIST'],
     ['bridge', 'stoop', 'bodega', 'counter', 'pizza', 'diner', 'roof', 'platform', 'park'], park=['BROOKLYN BRIDGE PARK', 'THE PROMENADE'],
     cross=['CRANBERRY ST', 'ORANGE ST', 'PINEAPPLE ST', 'CLARK ST', 'PIERREPONT ST', 'REMSEN ST'])
hood('sunsetpark', 'SUNSET PARK', 'brooklyn', ['tenement', 'low', 'prewar', 'low'], ['8 AV', '5 AV', '4 AV'], ['39 ST', '44 ST', '45 ST', '53 ST', '60 ST'],
     [('45 ST', 'R'), ('53 ST', 'R'), ('59 ST', 'N'), ('36 ST', 'D'), ('8 AV', 'N')],
     ['TAQUERIA', 'PANADERIA', 'NOODLES', 'DIM SUM', 'SEAFOOD', 'BAKERY', 'FRUIT & VEG', 'ENVIOS'], STREET + ['chinatown', 'platform', 'park'],
     park=['SUNSET PARK'], cross=['44 ST', '45 ST', '46 ST', '47 ST', '48 ST', '49 ST'], lang='es')
hood('bayridge', 'BAY RIDGE', 'brooklyn', ['low', 'prewar', 'brownstone', 'low'], ['3 AV', '5 AV', '4 AV'], ['86 ST', 'BAY RIDGE AV', '77 ST', 'BAY RIDGE PKWY', 'OVINGTON AV'],
     [('86 ST', 'R'), ('77 ST', 'R'), ('BAY RIDGE AV', 'R'), ('BAY RIDGE-95 ST', 'R')], ['PASTRY', 'PIZZA', 'BAKERY', 'HALAL', 'GRILL', 'DELI', 'PUB', 'DINER'],
     STREET + ['platform', 'park'], park=['OWLS HEAD PARK', 'SHORE ROAD PARK'], cross=['75 ST', '76 ST', '77 ST', '78 ST', '79 ST', '80 ST'])
hood('coney', 'CONEY ISLAND', 'brooklyn', ['low', 'tenement', 'office'], ['SURF AV', 'STILLWELL AV', 'MERMAID AV', 'NEPTUNE AV'], ['W 12 ST', 'W 15 ST', 'W 17 ST', 'W 8 ST'],
     [('CONEY ISLAND-STILLWELL AV', 'D'), ('CONEY ISLAND-STILLWELL AV', 'Q'), ('W 8 ST-NY AQUARIUM', 'F')],
     ['CLAM BAR', 'ARCADE', 'HOT DOGS', 'FRIED SHRIMP', 'GAMES', 'KNISHES', 'SOUVENIRS', 'ICE CREAM'],
     ['boardwalk', 'pizza', 'diner', 'bodega', 'counter', 'platform', 'avenue', 'block', 'court'], cross=['W 10 ST', 'W 12 ST', 'W 15 ST', 'W 16 ST', 'W 17 ST', 'W 19 ST'])
hood('brighton', 'BRIGHTON BEACH', 'brooklyn', ['low', 'prewar', 'tenement'], ['BRIGHTON BEACH AV', 'CONEY ISLAND AV', 'OCEAN PKWY'], ['BRIGHTON 6 ST', 'BRIGHTON 1 ST', 'BRIGHTON 11 ST', 'OCEANVIEW AV'],
     [('BRIGHTON BEACH', 'B'), ('BRIGHTON BEACH', 'Q'), ('OCEAN PKWY', 'Q')], ['ПРОДУКТЫ', 'АПТЕКА', 'КАФЕ', 'КНИГИ', 'BAKERY', 'FISH MARKET', 'PHARMACY', 'DELI'],
     ['boardwalk', 'el', 'train', 'bodega', 'counter', 'diner', 'laundromat', 'avenue', 'platform'], el=('BRIGHTON BEACH AV', 'Q'),
     cross=['BRIGHTON 1 ST', 'BRIGHTON 2 ST', 'BRIGHTON 3 ST', 'BRIGHTON 4 ST', 'BRIGHTON 5 ST', 'BRIGHTON 6 ST'], lang='ru')
# ----------------------------------------------------------------------------------------------------------- Manhattan
hood('harlem', 'HARLEM', 'manhattan', ['brownstone', 'prewar', 'tenement', 'brownstone'], ['MALCOLM X BLVD', 'ADAM C POWELL BLVD', 'FREDERICK DOUGLASS BLVD', 'ST NICHOLAS AV'],
     ['W 125 ST', 'W 135 ST', 'W 116 ST', 'W 128 ST', 'W 138 ST', 'W 145 ST'], [('125 ST', '2'), ('135 ST', '3'), ('116 ST', '2'), ('125 ST', 'A'), ('145 ST', 'A'), ('125 ST', '4')],
     ['SOUL FOOD', 'BARBER SHOP', 'FISH & CHIPS', 'BEAUTY SUPPLY', 'SNEAKERS', 'CHURCH', 'DELI GROCERY', 'AFRICAN RESTAURANT'], STREET + ['platform', 'court', 'park'],
     park=['MARCUS GARVEY PARK', 'MORNINGSIDE PARK'])
hood('chinatown', 'CHINATOWN', 'manhattan', ['tenement'], ['CANAL ST', 'BOWERY', 'EAST BROADWAY'], ['MOTT ST', 'PELL ST', 'BAYARD ST', 'MULBERRY ST', 'DOYERS ST', 'ELIZABETH ST'],
     [('CANAL ST', '6'), ('CANAL ST', 'N'), ('CANAL ST', 'J'), ('GRAND ST', 'B'), ('EAST BROADWAY', 'F')],
     ['DUMPLINGS', 'NOODLES', 'BAKERY', 'HERBS', 'SEAFOOD', 'TEA', 'BBQ', 'JEWELRY', 'FRUIT & VEG', 'DIM SUM'],
     ['chinatown', 'counter', 'bodega', 'laundromat', 'roof', 'platform', 'park', 'diner'], park=['COLUMBUS PARK'],
     cross=['BAYARD ST', 'PELL ST', 'MOSCO ST', 'WORTH ST', 'HESTER ST', 'GRAND ST'])
hood('les', 'THE LOWER EAST SIDE', 'manhattan', ['tenement', 'tenement', 'low'], ['ESSEX ST', 'DELANCEY ST', 'ALLEN ST', 'HOUSTON ST'],
     ['ORCHARD ST', 'LUDLOW ST', 'RIVINGTON ST', 'STANTON ST', 'BROOME ST', 'NORFOLK ST'], [('DELANCEY ST', 'F'), ('ESSEX ST', 'J'), ('EAST BROADWAY', 'F'), ('2 AV', 'F')],
     ['PICKLES', 'KNISHES', 'BAR', 'DELI GROCERY', 'TAILOR', 'BAKERY', 'RECORDS', 'NOODLES'], STREET + ['platform', 'park'],
     park=['SEWARD PARK', 'SARA D ROOSEVELT PARK'], cross=['RIVINGTON ST', 'STANTON ST', 'DELANCEY ST', 'BROOME ST', 'GRAND ST', 'HESTER ST'], says='the lower east side')
hood('eastvillage', 'THE EAST VILLAGE', 'manhattan', ['tenement', 'tenement', 'prewar'], ['1 AV', '2 AV', 'AV A', 'AV B', '3 AV'],
     ['ST MARKS PL', 'E 7 ST', 'E 9 ST', 'E 10 ST', 'E 6 ST', 'E 4 ST'], [('1 AV', 'L'), ('3 AV', 'L'), ('ASTOR PL', '6'), ('2 AV', 'F')],
     ['RAMEN', 'TATTOO', 'RECORDS', 'PIEROGI', 'BAR', 'DELI GROCERY', 'PIZZA', 'VINTAGE'], STREET + ['platform', 'park'], park=['TOMPKINS SQUARE'],
     cross=['E 5 ST', 'E 6 ST', 'E 7 ST', 'ST MARKS PL', 'E 9 ST', 'E 10 ST'], says='the east village')
hood('midtown', 'MIDTOWN', 'manhattan', ['office', 'office', 'prewar'], ['7 AV', '8 AV', 'BROADWAY', '6 AV', 'LEXINGTON AV', '3 AV'], ['W 42 ST', 'W 34 ST', 'W 45 ST', 'E 53 ST', 'W 47 ST'],
     [('TIMES SQ-42 ST', '1'), ('TIMES SQ-42 ST', '7'), ('34 ST-HERALD SQ', 'N'), ('GRAND CENTRAL-42 ST', '4'), ('42 ST-PORT AUTHORITY', 'A'), ('47-50 STS', 'B')],
     ['PHARMACY', 'HALAL', 'ELECTRONICS', 'SOUVENIRS', 'PIZZA', 'DELI', 'DINER', 'THEATER TICKETS'], ['plaza', 'avenue', 'pizza', 'diner', 'counter', 'roof', 'platform', 'park'],
     park=['BRYANT PARK'])
hood('washheights', 'WASHINGTON HEIGHTS', 'manhattan', ['prewar', 'prewar', 'tenement'], ['ST NICHOLAS AV', 'BROADWAY', 'AUDUBON AV', 'AMSTERDAM AV', 'FORT WASHINGTON AV'],
     ['W 181 ST', 'W 175 ST', 'W 168 ST', 'W 187 ST', 'W 190 ST', 'WADSWORTH AV'], [('181 ST', 'A'), ('190 ST', 'A'), ('175 ST', 'A'), ('181 ST', '1'), ('168 ST', '1'), ('191 ST', '1')],
     ['FARMACIA', 'BODEGA', 'UNISEX SALON', 'ENVIOS', 'CELULARES', 'RESTAURANTE', 'PANADERIA', 'LAVANDERIA', 'FRUTERIA'], STREET + ['platform', 'court', 'park'],
     park=['HIGHBRIDGE PARK', 'J HOOD WRIGHT PARK'], lang='es')
hood('inwood', 'INWOOD', 'manhattan', ['prewar', 'prewar', 'tenement', 'low'], ['BROADWAY', 'DYCKMAN ST', 'SHERMAN AV', '10 AV'], ['W 207 ST', 'W 204 ST', 'ISHAM ST', 'SEAMAN AV', 'W 215 ST'],
     [('INWOOD-207 ST', 'A'), ('DYCKMAN ST', 'A'), ('207 ST', '1'), ('215 ST', '1'), ('DYCKMAN ST', '1')],
     ['FARMACIA', 'BODEGA', 'UNISEX SALON', 'ENVIOS', 'RESTAURANTE', 'PANADERIA', 'LAVANDERIA', 'PIZZA'], STREET + ['el', 'train', 'platform', 'court', 'park'],
     el=('10 AV', '1'), park=['INWOOD HILL PARK', 'ISHAM PARK'], lang='es')
hood('hellskitchen', "HELL'S KITCHEN", 'manhattan', ['tenement', 'tenement', 'prewar'], ['9 AV', '10 AV', '8 AV'], ['W 46 ST', 'W 51 ST', 'W 44 ST', 'W 49 ST'],
     [('50 ST', 'C'), ('50 ST', '1'), ('42 ST-PORT AUTHORITY', 'A')], ['THAI', 'DELI GROCERY', 'BAR', 'PIZZA', 'LAUNDROMAT', 'TACOS', 'DINER', 'LIQUORS'],
     STREET + ['platform', 'park'], park=['DEWITT CLINTON PARK'], says="hell's kitchen")
# --------------------------------------------------------------------------------------------------------------- Bronx
hood('motthaven', 'MOTT HAVEN', 'bronx', ['tenement', 'brownstone', 'office', 'low'], ['WILLIS AV', '3 AV', 'BROOK AV', 'ALEXANDER AV', 'LINCOLN AV'],
     ['E 138 ST', 'E 140 ST', 'E 143 ST', 'E 136 ST', 'E 141 ST'], [('3 AV-138 ST', '6'), ('BROOK AV', '6'), ('CYPRESS AV', '6'), ('138 ST-GRAND CONCOURSE', '4'), ('3 AV-149 ST', '2')],
     ['BODEGA', 'FARMACIA', 'CUCHIFRITOS', 'UNISEX SALON', 'LAVANDERIA', 'BOTANICA', 'PIZZA', 'CHINESE FOOD'], STREET + ['platform', 'court', 'park'],
     park=['ST MARYS PARK'], lang='es')
hood('concourse', 'THE GRAND CONCOURSE', 'bronx', ['prewar', 'prewar', 'prewar', 'low'], ['GRAND CONCOURSE', 'WALTON AV', 'GERARD AV'], ['E 161 ST', 'E 167 ST', 'E 170 ST', 'MCCLELLAN ST', 'E 165 ST'],
     [('167 ST', 'B'), ('170 ST', 'D'), ('161 ST-YANKEE STADIUM', '4'), ('167 ST', '4'), ('170 ST', '4')],
     ['PHARMACY', 'DELI', 'BAKERY', 'SNEAKERS', 'CHECK CASHING', 'PIZZA', 'HAIR SALON', 'DINER'], STREET + ['platform', 'court', 'park'],
     park=['JOYCE KILMER PARK', 'FRANZ SIGEL PARK'], says='the grand concourse')
hood('fordham', 'FORDHAM', 'bronx', ['low', 'prewar', 'tenement', 'low'], ['FORDHAM RD', 'WEBSTER AV', 'JEROME AV', 'VALENTINE AV', 'KINGSBRIDGE RD'],
     ['E 188 ST', 'E 189 ST', 'CRESTON AV', 'RYER AV', 'E 187 ST'], [('FORDHAM RD', 'D'), ('FORDHAM RD', '4'), ('KINGSBRIDGE RD', '4'), ('183 ST', '4')],
     ['SNEAKERS', 'JEWELRY', 'CELL PHONES', 'DISCOUNT', 'BEAUTY SUPPLY', 'PIZZA', 'FARMACIA', 'SUPERMERCADO'], STREET + ['el', 'train', 'platform', 'court'],
     el=('JEROME AV', '4'))
hood('huntspoint', 'HUNTS POINT', 'bronx', ['low', 'tenement', 'low'], ['HUNTS POINT AV', 'SOUTHERN BLVD', 'GARRISON AV'], ['LONGWOOD AV', 'BRUCKNER BLVD', 'FAILE ST', 'LAFAYETTE AV'],
     [('HUNTS POINT AV', '6'), ('LONGWOOD AV', '6')], ['BODEGA', 'FISH MARKET', 'TIRES', 'AUTO PARTS', 'LAVANDERIA', 'PIZZA', 'CHINESE FOOD', 'CUCHIFRITOS'],
     ['avenue', 'bodega', 'counter', 'laundromat', 'diner', 'platform', 'block', 'court', 'stoop'], lang='es')
hood('longwood', 'LONGWOOD', 'bronx', ['tenement', 'low', 'tenement', 'office'], ['PROSPECT AV', 'WESTCHESTER AV', 'SOUTHERN BLVD', 'INTERVALE AV'], ['KELLY ST', 'BECK ST', 'DAWSON ST', 'E 156 ST', 'E 163 ST'],
     [('PROSPECT AV', '2'), ('INTERVALE AV', '5'), ('SIMPSON ST', '2'), ('LONGWOOD AV', '6')],
     ['BODEGA', 'FARMACIA', 'BARBER SHOP', 'PIZZA', 'CHINESE FOOD', '99c & UP', 'UNISEX SALON', 'LAVANDERIA'], STREET + ['el', 'train', 'platform', 'court'],
     el=('WESTCHESTER AV', '2'), lang='es')
hood('pelhambay', 'PELHAM BAY', 'bronx', ['low', 'low', 'brownstone'], ['WESTCHESTER AV', 'BUHRE AV', 'MIDDLETOWN RD', 'CROSBY AV'], ['MAYFLOWER AV', 'WILKINSON AV', 'HOBART AV', 'JARVIS AV', 'ROBERTS AV'],
     [('BUHRE AV', '6'), ('MIDDLETOWN RD', '6'), ('PELHAM BAY PARK', '6'), ('WESTCHESTER SQ', '6')],
     ['PASTRY', 'PIZZERIA', 'SALUMERIA', 'DELI', 'BAKERY', 'PUB', 'DINER', 'BARBER SHOP'], STREET + ['el', 'train', 'platform', 'park'],
     el=('WESTCHESTER AV', '6'), park=['PELHAM BAY PARK'])
hood('kingsbridge', 'KINGSBRIDGE', 'bronx', ['prewar', 'low', 'prewar'], ['BROADWAY', 'KINGSBRIDGE AV', 'JOHNSON AV'], ['W 231 ST', 'W 236 ST', 'W 238 ST', 'W 230 ST', 'TIBBETT AV'],
     [('231 ST', '1'), ('238 ST', '1')], ['DELI', 'PUB', 'PIZZA', 'DINER', 'BAKERY', 'LAUNDROMAT', 'PHARMACY', 'LIQUORS'], STREET + ['el', 'train', 'platform', 'park'],
     el=('BROADWAY', '1'), park=['VAN CORTLANDT PARK'])
# -------------------------------------------------------------------------------------------------------------- Queens
hood('astoria', 'ASTORIA', 'queens', ['low', 'low', 'tenement', 'prewar'], ['31 ST', 'STEINWAY ST', 'DITMARS BLVD', '30 AV', 'BROADWAY', 'ASTORIA BLVD'],
     ['30 AV', '23 AV', '33 ST', '36 ST', '28 AV'], [('ASTORIA-DITMARS BLVD', 'N'), ('ASTORIA BLVD', 'N'), ('30 AV', 'W'), ('BROADWAY', 'N'), ('36 AV', 'W'), ('STEINWAY ST', 'R')],
     ['ΚΑΦΕΝΕΙΟ', 'ΖΑΧΑΡΟΠΛΑΣΤΕΙΟ', 'TAVERNA', 'BAKERY', 'GYRO', 'HOOKAH', 'FLORIST', 'DELI'], STREET + ['el', 'train', 'platform', 'court', 'park'],
     el=('31 ST', 'N'), park=['ASTORIA PARK'], lang='el')
hood('jacksonhts', 'JACKSON HEIGHTS', 'queens', ['prewar', 'low', 'tenement', 'low'], ['ROOSEVELT AV', '37 AV', '35 AV', 'NORTHERN BLVD'], ['74 ST', '82 ST', '73 ST', '78 ST', 'BROADWAY'],
     [('74 ST-BROADWAY', '7'), ('82 ST-JACKSON HTS', '7'), ('JACKSON HTS-ROOSEVELT AV', 'E'), ('90 ST-ELMHURST AV', '7')],
     ['SWEETS & SNACKS', 'JEWELRY', 'TRAVEL AGENCY', 'MOMOS', 'TAQUERIA', 'ENVIOS', 'SARIS', 'CELL PHONES', 'BIRYANI'], STREET + ['el', 'train', 'platform', 'court', 'park'],
     el=('ROOSEVELT AV', '7'), park=['TRAVERS PARK'])
hood('woodside', 'WOODSIDE', 'queens', ['low', 'tenement', 'prewar'], ['ROOSEVELT AV', 'WOODSIDE AV', 'QUEENS BLVD', '39 AV'], ['61 ST', '58 ST', '52 ST', '65 PL', '69 ST'],
     [('61 ST-WOODSIDE', '7'), ('52 ST', '7'), ('69 ST', '7'), ('46 ST-BLISS ST', '7')], ['PUB', 'BAKERY', 'DELI', 'GRILL', 'THAI', 'FILIPINO FOOD', 'CARGO', 'PHARMACY'],
     STREET + ['el', 'train', 'platform', 'court'], el=('ROOSEVELT AV', '7'))
hood('corona', 'CORONA', 'queens', ['low', 'tenement', 'low'], ['ROOSEVELT AV', 'NATIONAL ST', 'JUNCTION BLVD', '108 ST', 'CORONA AV'], ['104 ST', '103 ST', '37 AV', '111 ST', '41 AV'],
     [('103 ST-CORONA PLAZA', '7'), ('111 ST', '7'), ('JUNCTION BLVD', '7')], ['TAQUERIA', 'PANADERIA', 'ENVIOS', 'BOTANICA', 'FARMACIA', 'FRUTERIA', 'TORTAS', 'LAVANDERIA'],
     STREET + ['el', 'train', 'platform', 'court', 'park'], el=('ROOSEVELT AV', '7'), park=['FLUSHING MEADOWS'], lang='es')
hood('flushing', 'FLUSHING', 'queens', ['low', 'prewar', 'office'], ['MAIN ST', 'ROOSEVELT AV', '39 AV', 'KISSENA BLVD', 'PRINCE ST'], ['41 AV', '40 RD', '37 AV', 'UNION ST', 'SANFORD AV'],
     [('FLUSHING-MAIN ST', '7')], ['DUMPLINGS', 'NOODLES', 'BAKERY', 'HOT POT', 'TEA', 'HERBS', 'SEAFOOD', 'KARAOKE', 'BBQ'],
     ['chinatown', 'avenue', 'counter', 'bodega', 'laundromat', 'diner', 'platform', 'roof', 'park'], park=['KISSENA PARK', 'FLUSHING MEADOWS'])
hood('ridgewood', 'RIDGEWOOD', 'queens', ['low', 'low', 'tenement'], ['MYRTLE AV', 'FRESH POND RD', 'FOREST AV', 'SENECA AV'], ['GATES AV', 'PALMETTO ST', 'HIMROD ST', 'LINDEN ST', 'WOODWARD AV', 'GREENE AV'],
     [('FOREST AV', 'M'), ('FRESH POND RD', 'M'), ('SENECA AV', 'M')],
     ['DELIKATESY', 'PIEKARNIA', 'BAKERY', 'PUB', 'DELI GROCERY', 'BUTCHER', 'LAUNDROMAT', 'PIZZA'], STREET + ['platform', 'park'], park=['GROVER CLEVELAND PARK'], lang='pl')
hood('lic', 'LONG ISLAND CITY', 'queens', ['office', 'office', 'prewar', 'low'], ['JACKSON AV', 'VERNON BLVD', 'QUEENS PLAZA', '21 ST'], ['44 DR', '48 AV', '50 AV', 'BORDEN AV', '11 ST'],
     [('VERNON BLVD-JACKSON AV', '7'), ('HUNTERS POINT AV', '7'), ('COURT SQ', 'G'), ('QUEENSBORO PLAZA', '7'), ('QUEENSBORO PLAZA', 'N')],
     ['COFFEE', 'BAR', 'DELI', 'PIZZA', 'THAI', 'WINE', 'TACOS', 'BAKERY'], ['avenue', 'el', 'train', 'roof', 'pizza', 'diner', 'counter', 'bodega', 'platform', 'park'],
     el=('QUEENS PLAZA', '7'), park=['GANTRY PLAZA'])
hood('rockaway', 'THE ROCKAWAYS', 'queens', ['low', 'low', 'tenement'], ['ROCKAWAY BEACH BLVD', 'SHORE FRONT PKWY', 'BEACH CHANNEL DR'], ['BEACH 90 ST', 'BEACH 97 ST', 'BEACH 105 ST', 'BEACH 116 ST'],
     [('BEACH 90 ST', 'A'), ('BEACH 98 ST', 'A'), ('BEACH 105 ST', 'A'), ('ROCKAWAY PARK-BEACH 116 ST', 'S')],
     ['TACOS', 'SURF SHOP', 'PIZZA', 'ICE CREAM', 'BAR', 'DELI', 'CLAM SHACK', 'BAIT & TACKLE'], ['boardwalk', 'el', 'train', 'bodega', 'counter', 'pizza', 'diner', 'platform', 'block'],
     el=('ROCKAWAY FWY', 'A'), says='the rockaways')
# ------------------------------------------------------------------------------------------------------- Staten Island
hood('stgeorge', 'ST. GEORGE', 'staten', ['low', 'prewar', 'office'], ['BAY ST', 'RICHMOND TER', 'HYATT ST', 'VICTORY BLVD'], ['STUYVESANT PL', 'HAMILTON AV', 'WALL ST', 'SCHUYLER ST', 'CARROLL PL'],
     [('ST. GEORGE', 'SIR'), ('TOMPKINSVILLE', 'SIR')], ['DELI', 'PIZZA', 'BAGELS', 'BAR', 'DINER', 'PHARMACY', 'SRI LANKAN FOOD', 'BARBER SHOP'],
     ['avenue', 'bodega', 'counter', 'pizza', 'diner', 'laundromat', 'stoop', 'roof', 'block', 'park'], park=['TOMPKINSVILLE PARK'], says='st. george')
hood('stapleton', 'STAPLETON', 'staten', ['low', 'tenement', 'low'], ['BAY ST', 'CANAL ST', 'VAN DUZER ST', 'TOMPKINS AV'], ['WATER ST', 'WRIGHT ST', 'BEACH ST', 'GRANT ST'],
     [('STAPLETON', 'SIR')], ['DELI', 'PIZZA', 'TAQUERIA', 'BAR', 'BARBER SHOP', 'LAUNDROMAT', 'BAKERY', 'LIQUORS'],
     ['avenue', 'bodega', 'counter', 'pizza', 'laundromat', 'stoop', 'diner', 'block', 'park'], park=['TAPPEN PARK'])
hood('portrichmond', 'PORT RICHMOND', 'staten', ['low', 'tenement', 'low'], ['PORT RICHMOND AV', 'CASTLETON AV', 'RICHMOND TER'], ['HEBERTON AV', 'PARK AV', 'VILLA AV', 'DECKER AV'],
     [], ['TAQUERIA', 'PANADERIA', 'ENVIOS', 'DELI', 'PIZZA', 'BARBER SHOP', 'TORTILLERIA', 'LAVANDERIA'],
     ['avenue', 'bodega', 'counter', 'pizza', 'laundromat', 'stoop', 'diner', 'block', 'court'], lang='es')
hood('newdorp', 'NEW DORP', 'staten', ['low', 'low', 'brownstone'], ['NEW DORP LN', 'HYLAN BLVD', 'RICHMOND RD'], ['ROSS AV', 'EDISON ST', 'BEACON AV', 'TYSENS LN'],
     [('NEW DORP', 'SIR')], ['PIZZERIA', 'DELI', 'BAGELS', 'BAKERY', 'NAIL SALON', 'PUB', 'DINER', 'PASTRY'],
     ['avenue', 'bodega', 'counter', 'pizza', 'diner', 'laundromat', 'stoop', 'block'])
hood('midland', 'MIDLAND BEACH', 'staten', ['low', 'low'], ['FATHER CAPODANNO BLVD', 'MIDLAND AV', 'HYLAN BLVD'], ['GRAHAM BLVD', 'LINCOLN AV', 'MIDLAND AV'],
     [], ['PIZZA', 'ICE CREAM', 'DELI', 'BAR', 'BAGELS', 'CLAM BAR'], ['boardwalk', 'pizza', 'diner', 'bodega', 'counter', 'block'])

# Stations by line, from the MTA map: what tests/test_nycfeel_places.py holds every (station, line) above against.
STATION_LINES = {
    'GREENPOINT AV': 'G', 'NASSAU AV': 'G', 'METROPOLITAN AV': 'G', 'BEDFORD-NOSTRAND AVS': 'G', 'MYRTLE-WILLOUGHBY AVS': 'G', 'COURT SQ': 'G 7 E M',
    'BEDFORD AV': 'L', 'LORIMER ST': 'L G', 'JEFFERSON ST': 'L', 'DEKALB AV': 'L B Q R', 'MYRTLE-WYCKOFF AVS': 'L M', '1 AV': 'L', '3 AV': 'L',
    'MARCY AV': 'J M Z', 'HEWES ST': 'J M', 'KOSCIUSZKO ST': 'J', 'GATES AV': 'J Z', 'ESSEX ST': 'J M Z', 'KNICKERBOCKER AV': 'M', 'CENTRAL AV': 'M',
    'FOREST AV': 'M', 'FRESH POND RD': 'M', 'SENECA AV': 'M',
    'KINGSTON-THROOP AVS': 'C', 'UTICA AV': 'A C', 'HIGH ST': 'A C', 'YORK ST': 'F', 'EAST BROADWAY': 'F', 'DELANCEY ST': 'F', '2 AV': 'F',
    'KINGSTON AV': '3', 'NOSTRAND AV': '3', 'CROWN HTS-UTICA AV': '3 4', 'PRESIDENT ST': '2 5', 'STERLING ST': '2 5', 'PARK PL': 'S', 'BOTANIC GARDEN': 'S',
    'CHURCH AV': '2 5 B Q', 'BEVERLY RD': '2 5 Q', 'NEWKIRK AV': '2 5', 'FLATBUSH AV': '2 5', 'CORTELYOU RD': 'Q', 'PARKSIDE AV': 'Q',
    'CLARK ST': '2 3', 'BOROUGH HALL': '2 3 4 5', 'COURT ST': 'R',
    '45 ST': 'R', '53 ST': 'R', '59 ST': 'N R', '36 ST': 'D N R', '8 AV': 'N', '86 ST': 'R', '77 ST': 'R', 'BAY RIDGE AV': 'R', 'BAY RIDGE-95 ST': 'R',
    'CONEY ISLAND-STILLWELL AV': 'D F N Q', 'W 8 ST-NY AQUARIUM': 'F Q', 'BRIGHTON BEACH': 'B Q', 'OCEAN PKWY': 'Q',
    '125 ST': '2 3 A B C D 4 5 6 1', '135 ST': '2 3 B C', '116 ST': '2 3 B C 6 1', '145 ST': 'A B C D 3 1',
    'CANAL ST': '6 N Q R W J Z A C E 1', 'GRAND ST': 'B D', 'ASTOR PL': '6',
    'TIMES SQ-42 ST': '1 2 3 7 N Q R W S', '34 ST-HERALD SQ': 'B D F M N Q R W', 'GRAND CENTRAL-42 ST': '4 5 6 7 S', '42 ST-PORT AUTHORITY': 'A C E', '47-50 STS': 'B D F M',
    '181 ST': 'A 1', '190 ST': 'A', '175 ST': 'A', '168 ST': 'A C 1', '191 ST': '1', 'INWOOD-207 ST': 'A', 'DYCKMAN ST': 'A 1', '207 ST': '1', '215 ST': '1', '50 ST': 'C E 1',
    '3 AV-138 ST': '6', 'BROOK AV': '6', 'CYPRESS AV': '6', '138 ST-GRAND CONCOURSE': '4 5', '3 AV-149 ST': '2 5', '167 ST': 'B D 4', '170 ST': 'B D 4',
    '161 ST-YANKEE STADIUM': 'B D 4', 'FORDHAM RD': 'B D 4', 'KINGSBRIDGE RD': 'B D 4', '183 ST': '4', 'HUNTS POINT AV': '6', 'LONGWOOD AV': '6',
    'PROSPECT AV': '2 5', 'JACKSON AV': '2 5', 'INTERVALE AV': '2 5', 'SIMPSON ST': '2 5', 'BUHRE AV': '6', 'MIDDLETOWN RD': '6', 'PELHAM BAY PARK': '6',
    'WESTCHESTER SQ': '6', '231 ST': '1', '238 ST': '1',
    'ASTORIA-DITMARS BLVD': 'N W', 'ASTORIA BLVD': 'N W', '30 AV': 'N W', 'BROADWAY': 'N W', '36 AV': 'N W', 'STEINWAY ST': 'M R',
    '74 ST-BROADWAY': '7', '82 ST-JACKSON HTS': '7', 'JACKSON HTS-ROOSEVELT AV': 'E F M R', '90 ST-ELMHURST AV': '7', '61 ST-WOODSIDE': '7', '52 ST': '7', '69 ST': '7',
    '46 ST-BLISS ST': '7', '103 ST-CORONA PLAZA': '7', '111 ST': '7', 'JUNCTION BLVD': '7', 'FLUSHING-MAIN ST': '7', 'VERNON BLVD-JACKSON AV': '7',
    'HUNTERS POINT AV': '7', 'QUEENSBORO PLAZA': '7 N W', 'BEACH 90 ST': 'A S', 'BEACH 98 ST': 'A S', 'BEACH 105 ST': 'A S', 'ROCKAWAY PARK-BEACH 116 ST': 'A S',
    'ST. GEORGE': 'SIR', 'TOMPKINSVILLE': 'SIR', 'STAPLETON': 'SIR', 'NEW DORP': 'SIR',
}
# The els that really run over a street (street, lines), by borough: tests hold every `el` above to these.
ELS = {
    'brooklyn': {'BROADWAY': 'J M Z', 'MYRTLE AV': 'M', 'BRIGHTON BEACH AV': 'B Q'},
    'manhattan': {'10 AV': '1'},
    'bronx': {'JEROME AV': '4', 'WESTCHESTER AV': '2 5 6', 'BROADWAY': '1'},
    'queens': {'31 ST': 'N W', 'ROOSEVELT AV': '7', 'QUEENS PLAZA': '7 N W', 'ROCKAWAY FWY': 'A S'},
    'staten': {},
}
# The platform scene is underground: where every station of the neighbourhood is on the el (or at grade), it is not offered.
for _k in ('woodside', 'corona', 'pelhambay', 'kingsbridge', 'rockaway', 'brighton', 'coney'):
    H[_k]['scenes'] = [s_ for s_ in H[_k]['scenes'] if s_ != 'platform']
BORO_NAME = {'brooklyn': 'brooklyn', 'manhattan': 'manhattan', 'queens': 'queens', 'bronx': 'the bronx', 'staten': 'staten island'}


def hoods_for(scenes_needed=(), boro=None):
    """The neighbourhoods that have every scene in scenes_needed (and are in boro, if given)."""
    return [k for k, h in H.items() if all(s in h['scenes'] for s in scenes_needed) and (boro is None or h['boro'] == boro)]


def line_of(h, r):
    """A line that stops in the neighbourhood (the el's when there is one, half the time), or None (no subway)."""
    ls = [ln for _s, ln in h['stations']]
    if h['el'] and (not ls or r.random() < 0.5): return h['el'][1]
    return r.choice(ls) if ls else None


def for_blender(key):
    """What nycgta needs of a neighbourhood (the plan's `hood`)."""
    h = H[key]
    return dict(key=key, name=h['name'], boro=h['boro'], kinds=h['kinds'], avenues=h['avenues'], sides=h['sides'], cross=h['cross'],
                shops=h['shops'], el=[h['el'][0], h['el'][1], LINE_COL[h['el'][1]]] if h['el'] else None,
                stations=[[s, ln, LINE_COL[ln]] for s, ln in h['stations']], park=h['park'])


def coverage(recipes):
    """What nyc.daily.aesthetic has posted of each format, neighbourhood, borough and event (recipes.json `nightly`
    entries of style nycfeel; clips from before pass 7 count as montage), and the neighbourhoods it never has."""
    n = {}
    for e in recipes.get('nightly', []):
        if e.get('style') != 'nycfeel': continue
        kn = e.get('knobs') or {}
        for k in ('format', 'hood', 'borough', 'event'):
            v = kn.get(k) or ('montage' if k == 'format' else None)
            if v: n.setdefault(k, {})[v] = n.setdefault(k, {}).get(v, 0) + 1
    n['never'] = sorted(set(H) - set(n.get('hood', {})))
    return n


def coverage_md(recipes, live=None):
    """The coverage as the section learn.py adds to studio/EXPERIMENTS.md."""
    c = coverage(recipes); out = ['## nycfeel coverage (nyc.daily.aesthetic)', '',
                                  'How often each format, neighbourhood, borough and event has been made (studio/nycfeel_places.py). '
                                  'Their views are in the knob table above (knobs format, hood, event, borough, caption).', '']
    if live is not None: out += ['Formats nightly may draw now: %s.' % ', '.join(live), '']
    for k in ('format', 'borough', 'event', 'hood'):
        v = c.get(k) or {}
        out.append('- %s: %s' % (k, ', '.join('%s %d' % (a, b) for a, b in sorted(v.items(), key=lambda x: -x[1])) or 'none yet'))
    out += ['- never shown: %s' % (', '.join(c['never']) or 'none'), '']
    return out
