"""Local reference lookups; optional CSV datasets are never fetched at runtime."""
import csv
from pathlib import Path
ROOT=Path(__file__).resolve().parent/'reference'
TYPES=dict(line.split('|',1) for line in '''A318|Airbus A318
A319|Airbus A319
A320|Airbus A320
A321|Airbus A321
A19N|Airbus A319neo
A20N|Airbus A320neo
A21N|Airbus A321neo
A332|Airbus A330-200
A333|Airbus A330-300
A339|Airbus A330-900neo
A359|Airbus A350-900
A35K|Airbus A350-1000
A388|Airbus A380-800
BCS1|Airbus A220-100
BCS3|Airbus A220-300
B733|Boeing 737-300
B734|Boeing 737-400
B737|Boeing 737-700
B738|Boeing 737-800
B739|Boeing 737-900
B38M|Boeing 737 MAX 8
B39M|Boeing 737 MAX 9
B37M|Boeing 737 MAX 7
B744|Boeing 747-400
B748|Boeing 747-8
B752|Boeing 757-200
B753|Boeing 757-300
B763|Boeing 767-300
B764|Boeing 767-400ER
B772|Boeing 777-200
B77L|Boeing 777-200LR / Freighter
B773|Boeing 777-300
B77W|Boeing 777-300ER
B788|Boeing 787-8 Dreamliner
B789|Boeing 787-9 Dreamliner
B78X|Boeing 787-10 Dreamliner
E170|Embraer 170
E175|Embraer 175
E190|Embraer 190
E195|Embraer 195
E290|Embraer E190-E2
E295|Embraer E195-E2
AT72|ATR 72
AT43|ATR 42-300
AT45|ATR 42-500
AT46|ATR 42-600
DH8D|De Havilland Dash 8-400
DH8C|De Havilland Dash 8-300
CRJ2|Bombardier CRJ200
CRJ7|Bombardier CRJ700
CRJ9|Bombardier CRJ900
CRJX|Bombardier CRJ1000
C17|Boeing C-17 Globemaster III
A400|Airbus A400M Atlas
C130|Lockheed C-130 Hercules
C30J|Lockheed Martin C-130J Super Hercules
P8|Boeing P-8 Poseidon
EUFI|Eurofighter Typhoon
F35|Lockheed Martin F-35 Lightning II
C172|Cessna 172 Skyhawk
C152|Cessna 152
PA28|Piper PA-28 Cherokee family
PC12|Pilatus PC-12
PC24|Pilatus PC-24
BE20|Beechcraft King Air 200
GLF5|Gulfstream V / G550
GLF6|Gulfstream G650
CL60|Bombardier Challenger 600 family
E55P|Embraer Phenom 300
C56X|Cessna Citation Excel family
H25B|Hawker 800 family
EC35|Airbus H135
EC45|Airbus H145
S92|Sikorsky S-92'''.splitlines())
AIRLINES=dict(line.split('|',1) for line in '''RJA|Royal Jordanian
SAS|Scandinavian Airlines
UAL|United Airlines
BAW|British Airways
THY|Turkish Airlines
KLM|KLM
EXS|Jet2
EZY|easyJet
EJU|easyJet Europe
EZS|easyJet Switzerland
RYR|Ryanair
RUK|Ryanair UK
MAL|Malta Air
DLH|Lufthansa
QTR|Qatar Airways
AFR|Air France
DAL|Delta Air Lines
FIN|Finnair
NAX|Norwegian
NOZ|Norwegian
SHT|British Airways Shuttle
VIR|Virgin Atlantic
AAL|American Airlines
ACA|Air Canada
WJA|WestJet
UAE|Emirates
ETD|Etihad Airways
SIA|Singapore Airlines
CPA|Cathay Pacific
ICE|Icelandair
WZZ|Wizz Air
WMT|Wizz Air Malta
WUK|Wizz Air UK
TOM|TUI Airways
TUI|TUIfly
LOG|Loganair
EIN|Aer Lingus
SWR|Swiss International Air Lines
AUA|Austrian Airlines
BEL|Brussels Airlines
LOT|LOT Polish Airlines
IBE|Iberia
VLG|Vueling
TAP|TAP Air Portugal
PGT|Pegasus Airlines
AEE|Aegean Airlines
ELY|El Al
ETH|Ethiopian Airlines
KAL|Korean Air
ANA|All Nippon Airways
JAL|Japan Airlines
FDX|FedEx Express
UPS|UPS Airlines
BCS|European Air Transport Leipzig
BOX|AeroLogic
CLX|Cargolux
GTI|Atlas Air
SVA|Saudia
MSR|EgyptAir
GFA|Gulf Air
OMA|Oman Air
AIC|Air India
QFA|Qantas
THA|Thai Airways
NKS|Spirit Airlines
JBU|JetBlue
SWA|Southwest Airlines'''.splitlines())
AIRPORTS={}
for line in '''MAN|EGCC|Manchester|United Kingdom
LBA|EGNM|Leeds Bradford|United Kingdom
LHR|EGLL|London Heathrow|United Kingdom
LGW|EGKK|London Gatwick|United Kingdom
STN|EGSS|London Stansted|United Kingdom
LTN|EGGW|London Luton|United Kingdom
EDI|EGPH|Edinburgh|United Kingdom
GLA|EGPF|Glasgow|United Kingdom
NCL|EGNT|Newcastle|United Kingdom
MME|EGNV|Teesside|United Kingdom
HUY|EGNJ|Humberside|United Kingdom
BHX|EGBB|Birmingham|United Kingdom
EMA|EGNX|East Midlands|United Kingdom
BRS|EGGD|Bristol|United Kingdom
BFS|EGAA|Belfast International|United Kingdom
DUB|EIDW|Dublin|Ireland
ARN|ESSA|Stockholm Arlanda|Sweden
GOT|ESGG|Gothenburg Landvetter|Sweden
BMA|ESSB|Stockholm Bromma|Sweden
CPH|EKCH|Copenhagen|Denmark
OSL|ENGM|Oslo|Norway
HEL|EFHK|Helsinki|Finland
AMS|EHAM|Amsterdam Schiphol|Netherlands
CDG|LFPG|Paris Charles de Gaulle|France
FRA|EDDF|Frankfurt|Germany
MUC|EDDM|Munich|Germany
MAD|LEMD|Madrid|Spain
BCN|LEBL|Barcelona|Spain
ALC|LEAL|Alicante|Spain
AGP|LEMG|Malaga|Spain
PMI|LEPA|Palma de Mallorca|Spain
TFS|GCTS|Tenerife South|Spain
LPA|GCLP|Gran Canaria|Spain
IST|LTFM|Istanbul|Türkiye
SAW|LTFJ|Istanbul Sabiha Gökçen|Türkiye
AMM|OJAI|Amman Queen Alia|Jordan
DXB|OMDB|Dubai|United Arab Emirates
DOH|OTHH|Doha|Qatar
JFK|KJFK|New York JFK|United States
EWR|KEWR|Newark|United States
SFO|KSFO|San Francisco|United States
LAX|KLAX|Los Angeles|United States
ORD|KORD|Chicago O'Hare|United States
DTW|KDTW|Detroit|United States
DFW|KDFW|Dallas Fort Worth|United States
YYZ|CYYZ|Toronto Pearson|Canada'''.splitlines():
    iata,icao,city,country=line.split('|'); AIRPORTS[iata]=AIRPORTS[icao]=f'{city}, {country}'

COUNTRIES = {'AW': 'Aruba', 'AF': 'Afghanistan', 'AO': 'Angola', 'AI': 'Anguilla', 'AX': 'Åland Islands', 'AL': 'Albania', 'AD': 'Andorra', 'AE': 'United Arab Emirates', 'AR': 'Argentina', 'AM': 'Armenia', 'AS': 'American Samoa', 'AQ': 'Antarctica', 'TF': 'French Southern Territories', 'AG': 'Antigua and Barbuda', 'AU': 'Australia', 'AT': 'Austria', 'AZ': 'Azerbaijan', 'BI': 'Burundi', 'BE': 'Belgium', 'BJ': 'Benin', 'BQ': 'Bonaire, Sint Eustatius and Saba', 'BF': 'Burkina Faso', 'BD': 'Bangladesh', 'BG': 'Bulgaria', 'BH': 'Bahrain', 'BS': 'Bahamas', 'BA': 'Bosnia and Herzegovina', 'BL': 'Saint Barthélemy', 'BY': 'Belarus', 'BZ': 'Belize', 'BM': 'Bermuda', 'BO': 'Bolivia', 'BR': 'Brazil', 'BB': 'Barbados', 'BN': 'Brunei', 'BT': 'Bhutan', 'BV': 'Bouvet Island', 'BW': 'Botswana', 'CF': 'Central African Republic', 'CA': 'Canada', 'CC': 'Cocos (Keeling) Islands', 'CH': 'Switzerland', 'CL': 'Chile', 'CN': 'China', 'CI': "Côte d'Ivoire", 'CM': 'Cameroon', 'CD': 'Congo, The Democratic Republic of the', 'CG': 'Congo', 'CK': 'Cook Islands', 'CO': 'Colombia', 'KM': 'Comoros', 'CV': 'Cabo Verde', 'CR': 'Costa Rica', 'CU': 'Cuba', 'CW': 'Curaçao', 'CX': 'Christmas Island', 'KY': 'Cayman Islands', 'CY': 'Cyprus', 'CZ': 'Czechia', 'DE': 'Germany', 'DJ': 'Djibouti', 'DM': 'Dominica', 'DK': 'Denmark', 'DO': 'Dominican Republic', 'DZ': 'Algeria', 'EC': 'Ecuador', 'EG': 'Egypt', 'ER': 'Eritrea', 'EH': 'Western Sahara', 'ES': 'Spain', 'EE': 'Estonia', 'ET': 'Ethiopia', 'FI': 'Finland', 'FJ': 'Fiji', 'FK': 'Falkland Islands (Malvinas)', 'FR': 'France', 'FO': 'Faroe Islands', 'FM': 'Micronesia, Federated States of', 'GA': 'Gabon', 'GB': 'United Kingdom', 'GE': 'Georgia', 'GG': 'Guernsey', 'GH': 'Ghana', 'GI': 'Gibraltar', 'GN': 'Guinea', 'GP': 'Guadeloupe', 'GM': 'Gambia', 'GW': 'Guinea-Bissau', 'GQ': 'Equatorial Guinea', 'GR': 'Greece', 'GD': 'Grenada', 'GL': 'Greenland', 'GT': 'Guatemala', 'GF': 'French Guiana', 'GU': 'Guam', 'GY': 'Guyana', 'HK': 'Hong Kong', 'HM': 'Heard Island and McDonald Islands', 'HN': 'Honduras', 'HR': 'Croatia', 'HT': 'Haiti', 'HU': 'Hungary', 'ID': 'Indonesia', 'IM': 'Isle of Man', 'IN': 'India', 'IO': 'British Indian Ocean Territory', 'IE': 'Ireland', 'IR': 'Iran', 'IQ': 'Iraq', 'IS': 'Iceland', 'IL': 'Israel', 'IT': 'Italy', 'JM': 'Jamaica', 'JE': 'Jersey', 'JO': 'Jordan', 'JP': 'Japan', 'KZ': 'Kazakhstan', 'KE': 'Kenya', 'KG': 'Kyrgyzstan', 'KH': 'Cambodia', 'KI': 'Kiribati', 'KN': 'Saint Kitts and Nevis', 'KR': 'South Korea', 'KW': 'Kuwait', 'LA': 'Laos', 'LB': 'Lebanon', 'LR': 'Liberia', 'LY': 'Libya', 'LC': 'Saint Lucia', 'LI': 'Liechtenstein', 'LK': 'Sri Lanka', 'LS': 'Lesotho', 'LT': 'Lithuania', 'LU': 'Luxembourg', 'LV': 'Latvia', 'MO': 'Macao', 'MF': 'Saint Martin (French part)', 'MA': 'Morocco', 'MC': 'Monaco', 'MD': 'Moldova', 'MG': 'Madagascar', 'MV': 'Maldives', 'MX': 'Mexico', 'MH': 'Marshall Islands', 'MK': 'North Macedonia', 'ML': 'Mali', 'MT': 'Malta', 'MM': 'Myanmar', 'ME': 'Montenegro', 'MN': 'Mongolia', 'MP': 'Northern Mariana Islands', 'MZ': 'Mozambique', 'MR': 'Mauritania', 'MS': 'Montserrat', 'MQ': 'Martinique', 'MU': 'Mauritius', 'MW': 'Malawi', 'MY': 'Malaysia', 'YT': 'Mayotte', 'NA': 'Namibia', 'NC': 'New Caledonia', 'NE': 'Niger', 'NF': 'Norfolk Island', 'NG': 'Nigeria', 'NI': 'Nicaragua', 'NU': 'Niue', 'NL': 'Netherlands', 'NO': 'Norway', 'NP': 'Nepal', 'NR': 'Nauru', 'NZ': 'New Zealand', 'OM': 'Oman', 'PK': 'Pakistan', 'PA': 'Panama', 'PN': 'Pitcairn', 'PE': 'Peru', 'PH': 'Philippines', 'PW': 'Palau', 'PG': 'Papua New Guinea', 'PL': 'Poland', 'PR': 'Puerto Rico', 'KP': 'North Korea', 'PT': 'Portugal', 'PY': 'Paraguay', 'PS': 'Palestine', 'PF': 'French Polynesia', 'QA': 'Qatar', 'RE': 'Réunion', 'RO': 'Romania', 'RU': 'Russia', 'RW': 'Rwanda', 'SA': 'Saudi Arabia', 'SD': 'Sudan', 'SN': 'Senegal', 'SG': 'Singapore', 'GS': 'South Georgia and the South Sandwich Islands', 'SH': 'Saint Helena, Ascension and Tristan da Cunha', 'SJ': 'Svalbard and Jan Mayen', 'SB': 'Solomon Islands', 'SL': 'Sierra Leone', 'SV': 'El Salvador', 'SM': 'San Marino', 'SO': 'Somalia', 'PM': 'Saint Pierre and Miquelon', 'RS': 'Serbia', 'SS': 'South Sudan', 'ST': 'Sao Tome and Principe', 'SR': 'Suriname', 'SK': 'Slovakia', 'SI': 'Slovenia', 'SE': 'Sweden', 'SZ': 'Eswatini', 'SX': 'Sint Maarten (Dutch part)', 'SC': 'Seychelles', 'SY': 'Syria', 'TC': 'Turks and Caicos Islands', 'TD': 'Chad', 'TG': 'Togo', 'TH': 'Thailand', 'TJ': 'Tajikistan', 'TK': 'Tokelau', 'TM': 'Turkmenistan', 'TL': 'Timor-Leste', 'TO': 'Tonga', 'TT': 'Trinidad and Tobago', 'TN': 'Tunisia', 'TR': 'Türkiye', 'TV': 'Tuvalu', 'TW': 'Taiwan', 'TZ': 'Tanzania', 'UG': 'Uganda', 'UA': 'Ukraine', 'UM': 'United States Minor Outlying Islands', 'UY': 'Uruguay', 'US': 'United States', 'UZ': 'Uzbekistan', 'VA': 'Holy See (Vatican City State)', 'VC': 'Saint Vincent and the Grenadines', 'VE': 'Venezuela', 'VG': 'Virgin Islands, British', 'VI': 'Virgin Islands, U.S.', 'VN': 'Vietnam', 'VU': 'Vanuatu', 'WF': 'Wallis and Futuna', 'WS': 'Samoa', 'YE': 'Yemen', 'ZA': 'South Africa', 'ZM': 'Zambia', 'ZW': 'Zimbabwe'}

def load():
    for filename,target in [('aircraft.csv',TYPES),('airlines.csv',AIRLINES),('airport_overrides.csv',AIRPORTS)]:
        path=ROOT/filename
        if path.exists():
            with path.open(encoding='utf-8-sig',newline='') as f:
                for r in csv.DictReader(f):
                    if r.get('code') and r.get('name'): target[r['code'].strip().upper()]=r['name'].strip()
    path=ROOT/'airports.csv'
    if path.exists():
        with path.open(encoding='utf-8-sig',newline='') as f:
            for r in csv.DictReader(f):
                if r.get('type')=='closed': continue
                city=(r.get('municipality') or r.get('name') or '').strip()
                country=(r.get('iso_country') or '').strip().upper()
                name=', '.join(v for v in [city,COUNTRIES.get(country,country)] if v)
                for k in ('iata_code','icao_code','gps_code'):
                    if r.get(k) and name: AIRPORTS.setdefault(r[k].upper(),name)
# Additional locally curated reference entries.
TYPES.update(dict(line.split('|',1) for line in """C5M|Lockheed C-5M Super Galaxy
C25B|Cessna Citation CJ3
A139|Leonardo AW139
A169|Leonardo AW169
AT76|ATR 72-600
B350|Beechcraft King Air 350
C150|Cessna 150
DA62|Diamond DA62
E145|Embraer ERJ145
E75L|Embraer E175 (long wing)
F406|Reims-Cessna F406 Caravan II
B23|Bristell B23""".splitlines()))
AIRLINES.update(dict(line.split('|',1) for line in """PAV|ProAir Aviation
RCH|US Air Mobility Command
RRR|Royal Air Force
SUI|Swiss Air Force
ABD|Air Atlanta Icelandic
EAG|Emerald Airlines
EWG|Eurowings
KLC|KLM Cityhopper
NJU|NetJets UK
PIA|Pakistan International Airlines
TVF|Transavia France
NSZ|Norwegian Air Sweden
VJH|VistaJet
BRO|2Excel Aviation""".splitlines()))
AIRLINES.update(dict(line.split('|',1) for line in """DKH|Juneyao Air
CHH|Hainan Airlines
ITY|ITA Airways
EAI|Emerald Airlines
ENT|Enter Air
JTD|Jettime
CFG|Condor
LHX|Lufthansa City Airlines
THT|Air Tahiti Nui
HOP|Air France HOP
BGA|Airbus Transport International""".splitlines()))
for iata,icao,name in [('RIX','EVRA','Riga, Latvia'),('KRS','ENCN','Kristiansand Kjevik, Norway')]:
    AIRPORTS[iata]=AIRPORTS[icao]=name
PASSENGER=set(AIRLINES)-set('PAV RCH RRR SUI ABD NJU VJH BRO FDX UPS BCS BOX CLX GTI BGA'.split())
# OpenFlights optional files, kept separate from curated overrides.
for filename,target,index in [('airlines.dat',AIRLINES,4),('planes.dat',TYPES,2)]:
    path=ROOT/filename
    if path.exists():
        with path.open(encoding='utf-8-sig',newline='') as f:
            for row in csv.reader(f):
                if len(row)>index and row[index].isalnum() and (filename!='airlines.dat' or (len(row)>7 and row[7]=='Y' and len(row[index])==3)):
                    target.setdefault(row[index].upper(),row[1] if filename=='airlines.dat' else row[0])
load()
MIL=set('RCH RRR SUI'.split()); CARGO=set('FDX UPS BCS BOX CLX GTI BGA'.split()); BUSINESS=set('PAV NJU VJH'.split())
MIL_TYPES=set('C5M C17 A400 C130 C30J P8 EUFI F35'.split())
BUS_TYPES=set('C25B C56X E55P GLF5 GLF6 CL60 H25B PC24'.split())
HELI=set('A139 A169 EC35 EC45 S92'.split())
GA=set('C150 C152 C172 PA28 DA62 B23'.split())
RARE=MIL_TYPES|set('A388 B744 B748'.split())
def classify(r):
    c=(r.get('callsign') or '')[:3]; t=(r.get('type') or '').upper()
    if c in MIL or t in MIL_TYPES: category='Military'
    elif c in CARGO: category='Cargo'
    elif t in HELI: category='Helicopter'
    elif c in BUSINESS or t in BUS_TYPES: category='Business'
    elif t in GA: category='General aviation'
    elif c in PASSENGER: category='Passenger'
    else: category='Unknown'
    r.update(category=category, airline_like=category=='Passenger', rare=t in RARE)
    return r

def enrich(r):
    call=r.get('callsign') or ''; t=r.get('type') or ''
    r.update(operator=AIRLINES.get(call[:3]) if len(call)>3 and call[3].isdigit() else None, aircraft_name=TYPES.get(t.upper()), origin_name=AIRPORTS.get((r.get('origin') or '').upper()), destination_name=AIRPORTS.get((r.get('destination') or '').upper()))
    return classify(r)
