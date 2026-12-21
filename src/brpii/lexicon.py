"""Common Brazilian first names and surnames, without accents and lowercase, used to tell a
person's name from any other run of capitalized words. Plus the words that introduce a
document or a name in Portuguese text."""

from __future__ import annotations

import unicodedata

FIRST_NAMES = frozenset(
    """
    abel abigail abilio abraao acacio ada adailton adair adalberto adalgisa adao adauto adeildo
    adeilson adelaide adelia adelina adelino adelmar adelmo adelson ademar ademilson ademir
    adenilson adenir aderbal aderval adevaldo adilio adilson admar admilson adolfo adonias adriana
    adriane adriano adriel adriele adroaldo aecio afonso afranio agatha agda agenor ageu agnaldo
    agnes agostinho agripino aguinaldo ailton airton alaide alan alana alaor alba alberico albertina
    albertino alberto albino alcebiades alceu alcides alcimar alcina alcino alcione alcir alda
    aldair aldemar aldemir aldeni aldenir aldenor aldenora alderita aldir aldo alecio alessandra
    alessandro alex alexander alexandra alexandre alexandrina alexandro alexia alexsander alexsandro
    alfeu alfredo alice alicia aline alisson allan almeri almerinda almir aloisio aloysio altair
    altamir altamiro altemar altino aluisio aluizio alvarina alvaro alvimar alvino alyne alysson
    amadeu amalia amanda amarildo amaro amauri ambrosio amelia americo amilton ana anacleto anailton
    ananias anastacia anastacio anderson andre andrea andreas andreia andrelina andressa andrey
    andreza angela angelica angelino angelita angelo anibal anildo anisio anita anivaldo anselmo
    antenor antero anthony antonella antonia antonieta antonina antonino antonio aparecida aparecido
    aparicio apolinario araci aracy araken argemiro ari ariadne ariane ariel arildo arilson ariosto
    ariovaldo aristeu aristides arivaldo arlan arlei arlene arlete arley arlindo armando armindo
    arnaldo arnobio arnoldo arnon aroldo arthur artur ary assusete astrid atila augusta augusto
    aurea aurelia aureliano aurelina aurelio aureo aurora aury auxiliadora avelino aylton ayres
    ayrton baltazar barbara barnabe bartolomeu basilio beatriz belarmino belchior belmiro benedicto
    benedita benedito benicio benito benjamim benjamin bento benvindo berenice bernadete bernard
    bernardete bernardo bertoldo betania betina bianca boaventura bonifacio braulio brenda breno
    brigida bruna bruno bryan caetano caio calebe camila camille camilo candido carina carl carla
    carlito carlos carlota carmelina carmelinda carmelita carmelo carmem carmen carolina caroline
    casimiro cassia cassiane cassiano cassio catarina caua cauan cecilia cecilio celestino celi
    celia celina celio celma celmo celso cesar cesario cezar charlene charles christian christiane
    cibele cicera cicero cintia cirilo cirlene ciro clara clarice clarissa claudemir claudete
    claudia claudiane claudinea claudinei claudineia claudineide claudio claudiomiro claudionor
    claus clayton clea cleber cledson cleia cleiciane cleide cleidiane cleidson cleiton clelia
    clemencia clemente cleomar cleonice cleonilda cleonilson cleusa cleuza cleverson cleyton
    clodoaldo clodomiro clotilde clovis conrado constancia constantino cornelio cosme cremilda
    creusa crispiniano cristian cristiana cristiane cristiani cristiano cristina cristine cristovam
    cristovao custodio dagmar dagoberto daiana daiane daise dalila dalmo dalton dalva damares damiao
    daniel daniela daniele danielle danila danilo darci darcilene darcilio darcy dario darlan
    darlene darli davi david davidson dayana dayane dayse debora deborah decio deise deivid dejair
    dejanira delaide delcio delcy delfim delfina delma delmar delmiro delson delzuita demetrio
    democrito denilson denis denise dennis deocleciano deodato deolinda derli dermeval deusdedit
    devanir diamantino diana diego dilermando dilma dilson dilza dimas dinah dinalva dinarte dinis
    dinora diogenes diogo dione dionisio dirce dirceu dirlei djair djalma djanira dolores domiciano
    domicio domingas domingos donato dora doraci doralice doris dorival dorothy douglas dulce durval
    durvalino eberhard edelson edelvira edemar edenilson edenir eder ederson edgar edgard edgardo
    edilaine edilberto edilene edileusa edileuza edilma edilson edimar edimilson edina edinaldo
    edinalva edinei edineia edineuza edio edite edith edivaldo edivan edivanda edivania edmar edmea
    edmilson edmundo edna ednaldo ednalva ednei edneia edson eduarda eduardo edvaldo edvan edvania
    edvard edvirges edward edwiges efigenia egidio elaine elcio elcy eldo eleandro eleazar elena
    elenice elenir elenita eleonora eleuterio eli eliana eliandro eliane elias eliel eliete eliezer
    eliezio elinaldo elio eliomar elisa elisabete elisabeth elisandra elisangela elisete eliseu
    elisio elivan elivelton eliza elizabete elizabeth elizangela elizete elizeu ellen elma elmo eloa
    eloi eloisa eloisio elpidio elsa elson elton elvio elvira elvis elza elzira emanoel emanuel
    emanuela emanuele emanuelle emerson emilia emiliano emilio emilson emily emmanoel emmanuel eneas
    enedina enilson enio enoque enrico enrique enzo epaminondas epitacio eraldo erasmo ercilia ercio
    erica erick ericson erika erinaldo erivaldo erivan erivelton ermelinda ernane ernani ernesto
    ernst eronildo eros esdras esmeralda estela ester estevao esther etelvina euclides eudes
    eufrasia eugenia eugenio eulalia euler eunice eurico eurides euridice eusebio eustaquio euzebio
    eva evaldo evandra evandro evanice evanildo evany evaristo evelin evelyn everaldo everson
    everton ewerton expedito ezequias ezequiel ezio fabiana fabiane fabianne fabiano fabio fabiola
    fabricia fabricio fabrizio fatima faustina fausto felicia feliciano felinto felipe felippe
    felisberto felix fernanda fernando fernao filipe filippe filomena firmino flavia flaviana
    flaviano flavio florencia florencio floriano florisvaldo francesco franciane franciele francieli
    francielle francinaldo francine francis francisca francisco franklin frederico fredie friedrich
    gabriel gabriela gabriele gael galdino gaspar gean geisa geisiane gelson genaro geneci genesio
    geni genilda genilson genival genivaldo genoveva george georgina geovana geovane geovani geralda
    geraldina geraldino geraldo gerardo gercino gerlane germano gerson gerusa geruza gervasio
    gessica getulio giacomo giancarlo gil gilberto gilcimar gilda gildasio gildete gildo gileno
    gilka gilliard gilmar gilmara gilmario gilson gilvan gilvanete gilvania giovana giovane giovani
    giovanna giovanne giovanni girlene gisela gisele giselle gislaine gisleine giulia giuliano
    giuseppe gizele gizelle gladys glauber glaucia glaucio glauco gleice gleidson gleisi glenda
    gleyce gloria godofredo gonzalo graca gracas graciano graciela graciele gracinda grasiela
    graziela graziele gregorio greice gualter guaraci guaracy guido guilherme guilhermina guiomar
    gumercindo gunter gunther gustava gustavo hamilton hans haroldo haydee heber hebert hector
    heinrich heitor helcio helder helena helenice heleno helia heliana helio hellen heloisa heloise
    heloiza helton helvio hely hemerson henri henrique henriqueta herbert hercilia herculano
    hercules heriberto herman hermano hermelinda hermenegildo hermes herminia herminio hernani hiago
    higino higor hilario hilda hildebrando hilton hipolito homero honildo honorio horacio hortencia
    hosana hudson hugo hugolino humberto iago ian iara iasmin idalina idalino idelfonso igor ilan
    ilda ildefonso ildete ildo ilmar ilson ilza immanuel ines ingrid iolanda iracema iraci iracilda
    iracy iraildes iran irani irany irene irineu iris isaac isabel isabela isabele isabella isabelle
    isadora isaias isaltina isaque isaura isidoro isis ismael isolda israel italo itamar ivaldo ivan
    ivana ivaneide ivanete ivani ivanice ivanilda ivanilde ivanildo ivanilson ivanir ivanira ivanise
    ives ivete ivo ivonaldo ivone ivonete ivonildo izabel izabela izabele izabella izaias izaura
    izidoro izilda jaci jaciara jacinta jacinto jacira jackeline jackson jacob jacqueline jacques
    jacson jacy jader jadiel jadir jadson jailson jaime jair jairo james jamil jamile janaina
    janaine janderson jandir jandira jane janete janice janine janio januario jaqueline jaques
    jarbas jardel javier jean jeane jeferson jefferson jenifer jeniffer jeova jeronimo jerusa jesse
    jessica jhonatan jhonny joab joacir joana joandson joanna joao joaquim joaquin joaquina jocelia
    jocelino jociane jocimar joel joelma joelson john joice joildo joilson jonas jonatan jonatas
    jonathan jonathas jones jonilson jordana jorge jorgete jorgina josafa jose joseane josefa
    josefina joseli joselia joselino joselita joselito joselma josemar josenilda josenildo joseph
    josete josevaldo josiane josias josiel josilda josilene josimar josimara josimeire josinaldo
    josino josivaldo jossandro josue jovelina jovelino jovino jovita joyce joziel jozimar juan
    juarez jucara jucelia jucelino jucilene jucimar jucimara judite judith judivan julia julian
    juliana juliane juliano julieta juliete julimar julio junia juraci juracy jurandir jurandyr
    jurema jurgen juscelino jussandra jussara justino juvenal juvencio kaio kaique karen karin
    karina karine karl karla karolina karoline kassia kassio katharina katherine katia katiane kauan
    keila kelen kellen kelly kely kenia ketlen kevin keyla klaus kleber kleiton konrad ladislau
    laercio laerte laiane laila lais lamartine lara larissa larisse laudelina laudelino laura
    laureano laurindo laurita lauro lavinia lazara lazaro lea leandra leandre leandro leda leidiane
    leidimar leila lelio leni lenilson lenita leny leocadia leocadio leomar leon leonardo leoncio
    leonel leonidas leonidio leonilda leonildo leonor leontina leopoldina leopoldo leticia levi levy
    lia licia licinio lidia lidiane ligia lilia lilian liliana liliane lincoln lindaci lindalva
    lindaura lindemberg lindinalva lindolfo lindomar linducindo lino lisandra lisandro livia
    lizandra loide lorena lorenzo lorival lorraine louise lourdes lourenco lourival luan luana lucas
    lucca lucelena lucelia lucia luciana luciane luciano lucicleide lucidalva lucidio luciene lucila
    lucilene lucilia lucimar lucimara lucimeire lucinda lucindo lucinei lucineia lucineide lucinete
    lucio lucivaldo lucrecia ludimila ludmila luigi luis luisa luisandro luiz luiza luna lupercio
    lurdes luzia luzimar luzinete lygia mabel macario madalena magali magaly magda magno maiara
    maicon maisa maite manoel manoela manuel manuela manuella mara marcal marcel marcela marcele
    marcelina marcelino marcella marcelle marcello marcelo marcia marciano marciel marcilene
    marcilio marcio marco marcolino marcone marconi marcos marcus margarete margareth margarida
    maria mariana mariane mariangela mariano maricela maricelia mariela marielle marielza marilda
    marilei marileia marileide marilene marilia marilu mariluce marilza marina marinalda marinalva
    marineide marinete marineuza marinez marinilda mario marisa marise maristela maristella
    marivaldo mariza marizelia marizete marlei marlene marley marli marlise marlon marlos marluce
    marlucia marly marta martha martin mary maryana maryane massami mateus mateusa matheus mathias
    matias matilde maura mauri mauriceia mauricelia mauricio maurilio maurina maurino mauro
    maximiano maximiliano maximino maxwell mayana mayara maycon mayra maysa meire melina melissa
    melquiades mercia messias micaela michael michel michela michele micheli michelle miguel mikael
    mikaela milca milena milene milton miralva mirela mirella miriam mirian mirna misael moab moacir
    moacyr moema moises moizes monalisa monica monique mucio murillo murilo mylena myriam myrian
    nadia nadir nadja naiara nair nancy napoleao nara natalia natalicio natalino natan natanael
    natasha natercia nathalia nathalie nathalya nathan nayara nazare nazareno nazario nazira nefi
    neide neila neilton neiva neivaldo nelci neli nelio nelita nelma nelsina nelson nereu neri
    nestor neuma neusa neuseli neuton neuza newton ney nicacio nicanor nicolas nicolau nicole
    nicolle nidia niklas nilce nilcea nilceia nilda nildete nildo nilma nilmar nilo nilsa nilson
    nilton nilva nilza nina nivalda nivaldo nivea nivia noah noel noeli noelia noemi noemia norbert
    norberto norival norma normando nubia octacilio octavio odair odenir odete odilia odilon odilson
    odirlei odorico og olavo oldemar olegario olga olimpio olindo oliver olivia olivio olympio omar
    ondina onesimo onildo onofre orestes orivaldo orlanda orlandina orlando orlei oscar osmar
    osmarina osmundo osni osvaldina osvaldo osvanir oswaldo otacilio otavia otaviano otavio otilia
    otilio otoniel otto ovidio ozana ozanir ozeas ozeias oziel pablo palmira pamela paola paolo
    pascoal patricia patricio patrick paul paula pauliana paulina paulino paulo pedrina pedro
    percival pericles peter petrolino petronio petrucio philippe piero pierre pietra pietro plinio
    poliana policarpo pollyana pollyanna priscila priscilla priscyla prudencio quirino quiteria
    rachel rafael rafaela rafaella railda raildo raimunda raimundo raissa ramiro ramon ramona
    ranulfo raphael raphaela raquel raul rayane raymundo rebeca regiane regina reginalda reginaldo
    regivaldo reinaldo rejane renan renata renato rene renilda renildo renilson renilza reynaldo
    ricardo riccardo richard rildo rinaldo riquelme rita rivaldo rivelino roberio robert roberta
    roberto roberval robinson robison robson rodney rodolfo rodolpho rodrigo rogelio roger rogeria
    rogerio rolando romao romario romeu romilda romildo romilson romualdo romulo ronald ronaldo
    ronan ronei roney ronildo ronilson ronivaldo rony roque rosa rosali rosalia rosalina rosalva
    rosalvo rosana rosane rosangela rosangelo rosaria rosaura rose roselaine roselene roseli roselia
    rosely rosemar rosemary rosemberg rosemeire rosemere rosemiro roseni rosenilda rosenildo rosenir
    rosiane rosicleia rosicler rosilane rosilda rosileide rosilene rosimar rosimary rosimeire
    rosinei rosineia rosineide rosinete rosivaldo rosivan rosivania rossana ruan rubem ruben
    rubenilson rubenita rubens rubia rudinei rui rute ruth rutineia ruy ryan sabrina salete salome
    salvio samanta samantha samara samira samuel sandoval sandra sandro sara sarah saturnino saulo
    savio sebastian sebastiana sebastiao selene selma selmo serafim sergio servulo severina severino
    sheila sheyla shirlei shirley sidinea sidinei sidnei sidneia sidney sigrid silas sileide silmar
    silmara silvana silvandira silvaneide silvanete silvania silvano silverio silvestre silvia
    silvino silvio simao simara simeao simone simoni sinara sinval sirlan sirlei sirleide sirlene
    sirley sivaldo sofia solange solon sonia sophia soraia soraya stefani stefany stela stephanie
    stephen steven suelen suelene sueli suellen suely sulamita susana susete suzana suzane suzete
    sydney sylvia sylvio taciana tadeu taina tainara tais tales talita talles tamara tamires tamiris
    tania tarcila tarcisio tarso tassia tatiana tatiane tatiani tatyana tayane tayna telma telmo
    teobaldo teodora teodoro teofilo teori tercio terencio teresa teresinha tereza terezinha thaina
    thais thaisa thaissa thales thalia thalita thalles thamires thatiane thayane thayna thaynara
    thayse theo theodoro thereza thiago thomas thomaz tiago tiburcio timoteo tito tobias tomas tomaz
    tulio ubaldo ubiratan uelinton ueslei uilson ulisses ulysses vagner valcilene valcir valda
    valdeci valdecir valdelice valdemar valdemir valdemira valdenia valdenice valdenir valdenor
    valdete valdevino valdilene valdimar valdinar valdinei valdineia valdir valdirene valdivia
    valdivino valdomiro valentim valentina valeria valeriano valerio valesca valeska valmir valmira
    valmor valquiria valtair valtenir valter vanda vandeilson vanderlea vanderlei vanderlucia
    vanderson vandir vaneide vanessa vania vanilda vanildo vanilson vantuir vanusa venancio vera
    veridiana veronica vicencia vicencio vicente vicentina victor victoria vilma vilmar vilmara
    vilson vinicius virgilio virginia virginio vitalino vitor vitoria vitorino vivaldo vivian
    viviana viviane viviani vladimir vladimiro wagner waldeci waldecir waldemar waldemiro waldenor
    waldete waldir waldomiro waldyr waleska walison walisson walkiria wallace wallisson walmir
    walquiria walter walton wanda wander wanderlan wanderlea wanderlei wanderleia wanderley
    wanderson wandir wanessa warley washington weder welder welington welinton weliton wellington
    welton wenceslau wendel wendell wender wescley weslei wesley weslley weverton wilian willame
    william williams willian willians wilma wilmar wilson wilton winfried wladimir wolfgang xisto
    yago yan yara yasmim yasmin yasmine yolanda yuri yvone zacarias zaira zeferino zeli zelia zelio
    zelma zenaide zenilda zenilde zenildo zenir zenita zenobio zenon zilah zilda zilma zilmar
    zoraide zuleica zuleide zuleika zuleima zulma zulmira
    """.split()
)

SURNAMES = frozenset(
    """
    abdala abdalla abdon abrantes abrao abreu accioly acioli acosta adorno affonso agostini agra
    aguiar aguilar aires albuquerque alckmin alcoforado alencar alencastro alexy almada almeida
    alonso altoe alvarenga alvares alvarez alves alvim amado amancio amaral amorim amorin andrade
    andreotti andrighi anjos antonelli antunes anunciacao aquino aragao aranha arantes araujo
    arcanjo arcoverde argolo arouca arraes arrais arruda ascencao ascensao asfor assad assis
    assumpcao assuncao ataide athayde avelar avila azambuja azeredo azevedo azzi bacelar baeta baiao
    balbino baldini balestra bandeira banhos baptista barbalho barbieri barbosa barcellos barcelos
    barreira barreto barros barroso basso bastos batista battisti becker bellini bellizze belmonte
    beltrao bemquerer benedetti beneti benetti benevides benjamin bentes benzi bergamo berger
    bernardes bernardi bernardino berti bertoldi bertolini bertolino bertoni bessa bezerra bianchi
    bianchini biasi bicalho biondi bitencourt bittar bittencourt boas boaventura boechat boff bolzan
    bomfim bonatto bonavides bonetti bonfim bonini borba borges borin borja bortoli bortolini
    bortolotti bortoluzzi botelho braga bragagnolo braganca branco brandalise brandao brandt braun
    bresciani bressan bretas brito britto brizola brossard brum brunetti buarque bueno buffon
    bugarin bulcao bulhoes bulos busato buzzi cabral cabrera caetano cahali caiado caires calado
    calamandrei calazans caldas caldeira calheiros calil calixto calmon calsing camargo camargos
    camelo camilo campbell campelo campos canaris cancado candiotto canedo canotilho cantanhede
    cantarelli cantuaria canuto capanema caparroz capelo capez capistrano cappelletti caputo cardim
    cardoso cardozo carlesso carletto carmo carmona carneiro carnelutti carrara carrazza carreiro
    carrijo carrilho caruso carvalhaes carvalhal carvalhido carvalho carvalhosa casagrande casimiro
    cassol castanheira castellani castelli castilho castro catao cattani cavalcante cavalcanti
    cavalheiro cavalieri cazarotto ceccon cedraz ceolin cernicchiaro cerqueira cerutti chagas chaib
    chalita chiarelli chimenti chiovenda cintra cipriano cirino cirne clementino coelho colaco
    colares colombo comparato conceicao conti corbellini cordeiro cordova correa correia corsi
    cortez costa costantini cotrim cotta coutinho couto crispim crivelli cruvinel cruz cueva cunha
    curi cury custodio d'avila daher dalla dallagnol dallari dalmolin daltro damasceno damasio
    damiani danelon dantas debastiani delfino delgado delmanto demarchi destefani dias didier
    dinamarco diniz dino dipp domingues donadon dorea doria dorneles dornelles dourado drummond
    duailibe duarte duran durao dutra dworkin eckert eizo eloy encarnacao escobar escorel espindola
    estevam esteves evangelista fabris facchini fachin fachini fadel fagundes falcao falcone
    faleiros fantin fantini faoro farah faria farias faustino favero feijo feitosa felicio feltrin
    fenelon feres fernandes fernandez ferrajoli ferrante ferrao ferrari ferraro ferraz ferrazza
    ferreira ferrer ferretti ferronato fialho fidelis figueira figueiredo figueiro figueredo
    filgueira filgueiras fiori fischer fiuza flach fleury florentino fogaca fonseca fontana fonteles
    fontoura fortunato fraga fragoso franca franciulli franco franzoni frazao freire freitas freixo
    frias fritsch frossard frota fujita fukuda fumagalli furlan furquim furtado fux gabrielli
    gadelha gadotti gagliano galdino galindo gallo gallotti galvao gama gandolfi gandra garbin
    garcez garcia garrido gaspar gasparetto gasparini gaudencio gazzola genro geraldes ghisi
    giacomelli giacomini giannini gimenes gimenez giordano girao giustina godinho godoi godoy goes
    gois gomes gomez gomide goncalo goncalves gondim gonsalves gontijo gonzaga gonzales gonzalez
    goulart gouvea gouveia gracie grau greco grillo grinover grossi guarnieri guedes guerin guerra
    guerreiro guidi guimaraes gurgel gurjao gusmao haddad harada hartmann hasegawa hashimoto hayashi
    heck henriques hernandez herrera herzog hess hirata hoffman hoffmann holanda honorato honorio
    horbach huber ikeda imbassahy inacio inoue irigoyen ishikawa jacinto jacome jakobs jansen jatene
    jesus jobim jordao jung junqueira justen karam kassab kato keller kelsen khouri kimura kirchner
    klabin klein kobayashi koch kohler kowalski kraemer kramer krause kruger kubo kuhn kukina kunz
    lacerda lacombe lage lages lamas lamego lameira lamounier landim lange lanza laranjeira larenz
    lazzari leal lehmann leitao leite leme lemes lemos leone lessa levenhagen lewandowski libanio
    liberato liborio liebman lima limongi linhares lins lira lobao lobato lobo locatelli lombardi
    lopes lopez lorenzetti lossio louredo loureiro lourenco louzada loyola lucchesi lucena ludwig
    lunardi lustosa lyra macabu macedo macena machado macieira maciel madeira maeda maffei magalhaes
    maggi magnani maia maier malaquias maldonado malerbi malheiros malta maluf mamede mancini
    mancuso manfredini manhaes mansur mantovani manzano marafon maranho marcal marchesi marchetti
    marchezan marchi marchiori marcolini marcolino marcondes mariani mariano marinho marinoni marins
    mariz maron marques marquez marra marroni marsico martinelli martinello martinez martini martins
    mascarenhas mascaro masiero masson matias matos matsumoto matta mattar mattei mattioli mattos
    mattoso mayer maynard mayrink mazur mazza mazzilli mazzini mazzola mazzuco medeiros medina
    meinberg meira meireles meirelles melgaco mello melo mendes mendez mendonca menegatti meneghetti
    meneguel meneses menezes menin menna mercadante merces mesquita messias meyer miguez milanez
    milani milhomem militao minozzo mirabete miranda miyamoto mizuno molina montanari monteiro
    montenegro moraes morais morales morato moreira moreno moretti morgado morimoto moro mota motta
    moura mourao mourthe moutinho mucio mueller muller munhoz muniz murakami muricy mussi nacif
    nader nakagawa nakamura nakayama nardes nascimento nassar natividade naves nazareth negrao
    negreiros neiva nepomuceno neri nery neumann neves nicacio nicoletti nicolini nishimura nobre
    nobrega nogueira nolasco noleto nonato novaes novais novak novelli nucci nunes nunez ogawa okada
    oliveira onishi ono orlandi ornelas orsi orsini ortiz oshiro osorio ottoni pacelli pacheco
    paciornik padilha padua paes pagliarini paim paiva paixao palhares palheiro palmeira paludo
    pamplona panizza pantoja paranagua paranhos pargendler parisotto paschoal pasini pasquali
    pasqualini passarelli passarinho passos patricio paulon pavan pavani pazzini pecanha pedreira
    pedrini pedrosa pedroso pedrozo peduzzi peixoto pelegrini pelegrino pellegrini pellegrino
    pellizzari peluso penido penna penteado perdigao pereira peres perez perin perini perrone
    pertence pertile pessanha pessoa pestana petersen peterson petry pezzini picanco piccinini
    piccoli piedade pilati pimenta pimentel pinheiro pinho pinto piovesan pires pitanga pitombo
    pitta piva pizzatto poletto policarpo pompeo pompeu porciuncula porfirio portela portella
    portinari porto possamai pozza prado prates prestes proenca purificacao quaglia quaresma
    queiroga queiroz quintana quintao quintela quintino quirino rabello rabelo rached ramalho
    ramires ramirez ramos rangel raposo rauber ravagnani rebelo reboucas regis rego reichert reinert
    reis resende rezek rezende ribas ribeiro ricci richter righi rigo rigon rinaldi rizzardo rizzi
    rizzo rizzotto rocha rodovalho rodrigues rodriguez roldao rolim romanelli romano romeiro romero
    roncaglia ronchi roriz rosado rosario rossato rosseto rossetti rossetto rossi rossini rousseff
    roxin roza rubim rufino ruiz ruschel saad sabatini sabbag sabino saboia sacramento saes saito
    sakamoto salazar saldanha sales salgado salgueiro salles salomao salustiano salvatori sampaio
    sanches sanchez sander sandoval sandri sanseverino sant'ana sant'anna santana santanna santiago
    santin santini santoro santos saraiva sardinha sarmento sarney sarti sartori sasaki sato
    saturnino scalco scartezzini scheffer scherer scheuermann schietti schmidt schmitt schmitz
    schneider schroeder schultz schulz schuster schwartz seabra segatto seidel seixas sena senna
    sepulveda sequeira serafim serafini serpa serrano sertorio sherman shimizu shiraishi silva
    silveira silvestre silvestrini simao simas simoes simonetti simonini siqueira sirqueira slongo
    soares sobral sobreira sobrinho sodre soledade soriano sousa souto souza spagnol sperandio
    spinelli spinola stefanello steffen stein stoco stolze strapasson streck studart suassuna
    sundfeld sussekind suzuki tabosa takahashi takeda tamura tanaka taniguchi tanuri taques tartuce
    tavares taveira tavora tedesco teixeira teles telles temer temporao tenorio thome tinoco toffoli
    toledo tolentino tomaz tomazini tonello tonetto tonin toniolo tornaghi torquato torres toscano
    tosta tostes tourinho trajano travassos trevisan trigueiro trindade trisotto tristao trombini
    turra uchoa ueda uehara ulhoa uyeda vaccari valadao valadares valente valentini valerio valim
    valle valverde vanzella varejao varela varella vargas vasconcellos vasconcelos vasques vaz veiga
    velasco velloso veloso vendramini venosa ventorim ventura venturini veras vergara vergueiro
    verissimo versiani vescovi viana vianna vicentini victorio vidal vidigal vidotti viegas vieira
    vilaca vilanova vilar vilarinho vilas vilela vilhena villaca villanova villar villas villela
    vincenzi viotti visitacao vitorino vitorio viveiros volpato volpi wambier wanderley watanabe
    weber weiss welzel werneck werner wolff xavier yamada yamaguchi yamamoto yamashita yoshida
    zaffaroni zago zaidan zamboni zampieri zanatta zandona zanella zanetti zanin zanon zanotti
    zanotto zardo zavascki ziliotto zimmer zimmermann zorzi zucchi zveiter zymler
    """.split()
)

PARTICLES = frozenset({"da", "de", "do", "das", "dos", "e", "d"})
GENERATIONAL = frozenset({"filho", "filha", "junior", "jr", "neto", "neta", "sobrinho", "segundo"})

# Words that start place names: a first name right after them is part of a place ("São Paulo").
PLACE_PREFIXES = frozenset(
    "sao santa santo santos rio vila jardim parque porto campo campos monte nova novo bom boa belo bela "
    "praia ilha lagoa serra vale ponte fazenda colegio escola hospital igreja rua avenida praca".split()
)

# Words that, right before a number, say it is NOT personal data (order, protocol, invoice...).
NOT_PERSONAL = (
    "pedido",
    "protocolo",
    "nota",
    "nf",
    "nfe",
    "codigo",
    "cod",
    "ordem",
    "boleto",
    "fatura",
    "lote",
    "serie",
    "chamado",
    "ticket",
    "processo",
    "matricula do imovel",
    "sku",
    "id",
    "ref",
    "referencia",
)

# Words that, right before a value, say what it is. Lowercase and without accents.
CONTEXT: dict[str, tuple[str, ...]] = {
    "cpf": ("cpf", "c.p.f"),
    "cnpj": ("cnpj", "c.n.p.j"),
    "phone": ("tel", "telefone", "fone", "celular", "cel", "whatsapp", "whats", "contato", "ligar"),
    "cep": ("cep",),
    "card": ("cartao", "credito", "debito", "card"),
    "pis": ("pis", "pasep", "nis", "nit"),
    "voter_id": ("titulo", "eleitor", "eleitoral"),
    "cns": ("cns", "sus", "cartao sus", "cartao nacional de saude"),
    "plate": ("placa", "veiculo", "carro", "moto"),
    "name": ("nome", "sr", "sra", "srta", "dr", "dra", "cliente", "paciente", "aluno", "aluna", "titular"),
    "birth_date": ("nascimento", "nasc", "nascido", "nascida", "dn", "data de nascimento", "aniversario"),
}


# Used by names.py to tell people from everything else that is capitalized.

# Words that end a name or cannot open one: roles, institutions, months, states, legal and
# office vocabulary.
NOT_NAMES = frozenset(
    """
    abraco abracos abril ac acao acoes acolho acompanha acompanharam acompanhou acordam acordao
    acusada acusado adc ademais adi adin adjunta adjunto adjuntos administradora administrativa
    administrativo ado adpf adv advocacia advogada advogadas advogado advogados advs afirma afirmou
    agdas agdo agdos agencia agenda agint agora agosto agr agravada agravadas agravado agravados
    agravante agravantes agravo agravos agrg agte agtes agu ai ainda al alega alegou alem alimentos
    alinea almirante alte aluna aluno am amanha amicus analise analista anatel aneel anexo ante
    antes aos ap apartamento apda apdo apdos apelacao apelada apeladas apelado apelados apelante
    apelantes apn apos aposentada aposentado aposentados apresenta apresentou aprovado apte aptes
    aquela aquele ar aracaju aresp argentina arquive arquivo art artigo artigos arts assembleia
    assessor assessora assessoria assim assina assinado assinatura assinou assistencia assistente
    assistentes associacao associados assunto ata ate atenciosamente atendente atendimento att
    audiencia auditor auditora ausente ausentes autarquia autarquico auto autor autora autores
    autoridade autos auxiliar ba bacen bairro banco belem beneficiaria beneficiario bloco boa bom
    botao brasil brasileira brasileiro brasileiros brasilia brig brigadeiro cadastro caixa camara
    camaras cancelado candidata candidato cap capital capitao capitulo caput cara carnaval caro
    cartao cartorio casa casada casado casas caso casos cdc ce cef cel celular cem cep certidao cf
    chefe cia cinco citacao cite civel civil classista classistas cliente clinica clt cnj cnmp cnpj
    coator coatora codigo colaborador colaboradora colegio colenda colendo coligacao com comarca
    comercial comercio comissao comite como companhia compareceram compareceu competencia
    complementar compra comunique concedido concluido condenada condenado condominio confederacao
    conflito conforme congresso conheco conjuge conjunto conselheira conselheiras conselheiro
    conselheiros conselho considerando consta constam constitucional constitucionalidade
    constituicao construtora consultoria consumidor conta contas contato contra contrato contratos
    contudo convocada convocadas convocado convocados cooperativa coordenacao coordenador
    coordenadora cordialmente coronel corpus corregedor corregedora corte covid cpc cpf cpp credito
    crfb crime criminais criminal cristo ctn cuiaba cuida cuja cujo cumpra cumprimento curador
    curadora curiae curitiba dados dano danos data decano decidendi decima decimo decisao declara
    declaracao declarou decreto defensor defensora defensoria deferido defesa delegacia delegada
    delegadas delegado delegados dem demais denuncia denunciada denunciado departamento depois
    deputada deputadas deputado deputados deram des desa desconhecido desde desembargador
    desembargadora desembargadoras desembargadores designada designado despacho determino deus dez
    dezembro df diario dictum digitalmente direito direitos direta diretor diretora diretoria
    discutidos dispositivo disse distribuidora distritais distrital distrito divisao divorciada
    divorciado dj dje documento dois dom domingo dona dou douta douto doutor doutora doutoras
    doutores doze dr dra dras drogaria drs duas durante duvida eca economica ed edcl edificio
    editora educacao egregia egregio eireli ela elas ele eleito eleitor eleitora eleitorais
    eleitoral eles eletrica eletrobras eletronicamente eletronico em email embargada embargadas
    embargado embargados embargante embargantes embargo embargos embda embdo embora embte emenda
    ementa eminente empreendimentos empregada empregado emprego empresa empresaria empresarial
    empresario empresas encaminhar endereco energia engenharia engenheira engenheiro enquanto entao
    entre entrega enviado enviar epp erro es escala escola escritorio escriva escrivao especial
    espolio esposa esposo esq essa esse esta estado estados estaduais estadual este estudante estudo
    europa ex excelencia excelentissima excelentissimo execucao executada executado executivo
    exequente exm exma exmo exmos expeca extraordinaria extraordinario facebook faculdade falar
    falida familia familias farmacia fato fatos favor favorecida favorecido fazenda fed federacao
    federais federal federativa feira feliz ferias festas fevereiro figura filiada filiado
    financeira fiscal fisica fl florianopolis fls foro fortaleza frei fumus funcionaria funcionario
    fundacao fundamento fundamentos gabinete gen general genitor genitora gerais geral gerencia
    gerente go goiania google governador governadora governo grata grato grupo habeas havendo hc
    herdeiro herdeiros hoje holding horario hospital ibama ibge igreja ilma ilmo ilustre imobiliaria
    impda impdo impedida impedido impetrada impetrado impetrados impetrante impetrantes improvido
    impte imptes inciso inconstitucionalidade incorporadora incra indeferido indiciada indiciado
    indireta industria industrias informa informou inq inquerito inscrita inscrito inss instagram
    instituto instrucao instrumento intda intdo intdos interessada interessadas interessado
    interessados internacional internet interno intimacao intime intimem inventariante investigada
    investigado investimentos irma isso isto item iuris janeiro jornalista judiciais judicial
    judiciario juiz juiza juizado juizas juizes juizo julgado julgador julgamento julgo julho junho
    juri juridica juridico juros jus justica legislativa legislativo lei leiga leigo leis leste
    licenciado ligar liminar limite lista litisconsorte litisconsortes livro logo loja lojas lote
    ltda ma maceio mae magistrada magistrado magistrados maio maior maioria major manaus mandado
    manifesta manifestou marido mas massa mato mdb me mediante medica medico medida menor mensagem
    mercado merito metodo meu mg mi microsoft mil militar militares min minha ministerio ministra
    ministras ministro ministros motors mp mpdft mpe mpf mpt ms mt multa municipais municipal
    municipio n nacional nao narra narrou nas natal navio negado negaram nego nenhum nessa nesse
    nesta neste nihil nome nona nono norma normativa norte nos nossa nota nove novembro nucleo
    numero oab obiter obrigada obrigado obs oeste ofendida ofendido oficial oficie oi oitava oitavo
    oito ola omnes onde online ontem onze operadora ordem ordinaria orgao orgaos origem originario
    outorgado outorgante outra outras outro outros outubro ouvidor pa paciente pacientes pacte
    pactes padaria padre pagamento pagina pai para parabens paragrafo parcial parte partes
    participacoes participaram partido pascoa pasta pastor pb pcdob pdt pe pec pedido pela pelas
    pelo pelos penal pendente perante pergunta periculum perita perito pessoas pet peticao petrobras
    pgr pi pje pl planilha plantonista plantonistas plenaria plenario pleno pmdb poder pois policia
    por porem porque portador portadora portanto portaria portugal posto postulandi pps pr prazo
    preco prefeita prefeito prefeitura preliminar preliminares presente presentes presidente
    previdencia prezada prezado prezados primeira primeiro primeiros privada privado problema proc
    procedimento processo processos processual procs procurador procuradora procuradoras
    procuradores procuradoria produto produtos prof profa professor professora professoras
    professores projeto promotor promotora promotoras promotores prova provas provido provisoria psb
    psdb psol pt ptb publica publicacao publico publicos publique pv quadra quadro qual quando
    quarta quarto quatro que queixa quem querelado querelante quinta quinto quinze quorum razoes rcl
    re recda recdo recdos recebido receita recife reclamacao reclamada reclamado reclamante
    reclamantes recorrente recorrentes recorrida recorridas recorrido recorridos recte rectes
    recurso recursos redator redatora rede ref reformatio regimental regimento regionais regional
    registre rejeitado rejeito rel relata relatados relator relatora relatores relatorio relatou
    representacao representada representado representante republica reqda reqdo reqte reqtes requer
    requerente requerentes requereu requerida requerido requeridos requerimento residencial
    residente resolucao resp responsavel resposta resultado resumo reu reuniao reus revisor revisora
    revisores rg rhc rj rms rn ro rr rs sa sabado salario saldo saneamento sargento saude sc se
    secao seccional secretaria secretario segue seguem segunda segundo segurada segurado seguradora
    seguranca seguros seis sem senado senador senadora senadoras senadores sendo senha senhor
    senhora senhoras senhores senhoria sensu sentenca sentenciada sentenciado sentenciante servico
    servicos servidor servidora sessao sete setembro setima setimo setor seu seus sexta sexto sgt
    sindicato sindico singular sistema sistemas site sitio sob sobre socia social sociedade socio
    soldado solicita solicitou solteira solteiro sorteado sp sr sra sras srs srta status stf stj sua
    suas suboficial subprocurador subprocuradora substituta substitutas substituto substitutos
    subtenente sucessor sucessores sul sumula superior supermercado suporte supremo sus suscitada
    suscitado suscitante sustenta sustentou tabela tambem taxa tce tcm tcu tecnica tecnico
    tecnologia tela telecom telecomunicacoes telefone telefonica tema ten tendo tenente terca
    terceira terceiro teresina termo territorios testemunha titular titulares titulo tj tjdft tjmg
    tjrj tjrs tjsp to todas todavia todos togado total trabalhador trabalhadora trabalho transporte
    transportes trata tre tres trf tribunais tribunal tributaria tributario trinta trt tse tst turma
    turmas turno tutela tutelar tutelares tutor tutora twitter ultimos um uma unanime unanimidade
    uniao unica unico unidade unidos universidade universitaria universitario universitarios
    urgencia usuaria usuario valor valores vara veiculos vencida vencido vencidos venia vereador
    vereadora vereadoras vereadores verifica viacao vice vinculante vinte visto vistos vitima viuva
    viuvo vogal vossa votaram voto votos votou whatsapp youtube
    """.split()
)

# Before a name, they make it a place, a business or something named after a person.
PLACES_AND_THINGS = frozenset(
    """
    aeroporto alameda aldeia av avenida bairro banco barra beco bela belo biblioteca boa bom camara
    campo campos capital centro cidade colegio comarca condominio construtora distrito drogaria
    edificio empresa escola estadio estado estrada farmacia fazenda feira firma foro forum foz
    fundacao grupo hospital hotel igreja ilha instituto jardim lagoa largo lei loja monte morro
    municipio museu nova novo padaria palacio parque ponte porto povoado praca praia prefeitura
    premio regiao ribeirao rio rod rodovia rua santa santo santos sao secao serra setor subsecao
    supermercado teatro transportadora travessa usina vale vara viacao viaduto viela vila zona
    """.split()
)

# Places, brands and ordinary words often written only with a capital letter. They teach the
# spelling model how words that are not names look.
SPELLING_NOT_NAMES = frozenset(
    """
    aberto acre acusacao africa agenda alagoas alegre alemanha alto amapa amazonas america amil
    analise anapolis android ante aprovado araguari araxa arquivo asia ativo bahia baixo bauru betim
    bis blumenau bolivia boni botao bradesco campinas cancelado canoas cartao caruaru cascavel caso
    casos caxias ceara ceilandia chevrolet chile china chrome colombia compra concedido concluido
    conclusao conta contagem contas contrato contratos crimes dano danos data decidendi deferido
    defesa diadema dictum dinheiro divinopolis duvida emprego empresa empresas endereco entrega
    enviado erga erro escala espanha estados estudo excel extra fato fatos fechado ferias fiat ford
    fumus goias grande grosso guara guarulhos honda horario horizonte idem ilheus improvido inativo
    indeferido inglaterra integralmente introducao ipatinga iphone itabuna italia itau itauna iuris
    janeiro japao joinville juazeiro jundiai juros jus lato limeira limite linux lisboa lista
    londres londrina luziania macapa madri maioria maringa materiais material mensagem mercosul
    metodo mexico minas mora moral motorola multa natal negado niteroi nova novo numero nunc obiter
    objetivo office olinda omnes osasco ouro outlook pagamento palmas para paracatu paraguai paraiba
    parana parcial parcialmente paris pasta patos pejus pelotas pena penas pendente pequeno pergunta
    periculum pernambuco pessoas petita petrolina petropolis piaui piracicaba planaltina planilha
    pocos postulandi preco preso primeiros prisao problema produto prova provas provido quo quorum
    ratio recebido reformatio rejeitado relacao resposta resultado resumo reuniao roma rondonia
    roraima rua sabara salario saldo samambaia samsung santander senha sensu sergipe sistema
    sobradinho sorocaba status stricto suporte taguatinga taxa tela telefone tocantins total toyota
    trabalho tunc turno uberaba uberlandia ultimos ultra unanime unibanco unidos unimed uruguai
    usuario valor valores varginha velho vencido venda venia volkswagen windows word
    """.split()
)

# A name comes right after them.
PERSON_TITLES = frozenset(
    """
    adv advogada advogadas advogado advogados advs almirante alte brig brigadeiro capitao cel
    conselheira conselheiras conselheiro conselheiros coronel defensor defensora delegada delegadas
    delegado delegados deputada deputadas deputado deputados des desa desembargador desembargadora
    desembargadoras desembargadores dom dona doutor doutora doutoras doutores dr dra dras drs
    excelentissima excelentissimo exm exma exmo gen governador governadora juiz juiza juizas juizes
    min ministra ministras ministro ministros perita perito prefeita prefeito procurador procuradora
    procuradoras procuradores prof profa professor professora professoras professores promotor
    promotora promotoras promotores redator redatora rel relator relatora revisor revisora sargento
    senador senadora senadoras senadores senhor senhora senhoras senhores sgt soldado sr sra sras
    srs srta suboficial subprocurador subprocuradora subtenente ten tenente vereador vereadora
    vereadoras vereadores vogal
    """.split()
)

# Parties in a case and form fields: a name comes after them and a colon, dash or bar.
PARTY_LABELS = frozenset(
    """
    acusada acusado agda agdas agdo agdos agravada agravadas agravado agravados agravante agravantes
    agte agtes apda apdo apdos apelada apeladas apelado apelados apelante apelantes apte aptes
    assistente autor autora autores beneficiaria beneficiario cliente condenada condenado contato
    denunciada denunciado embargada embargadas embargado embargados embargante embargantes embda
    embdo embte executada executado exequente favorecida favorecido impda impdo impetrada impetrado
    impetrante impetrantes impte imptes intda intdo intdos interessada interessadas interessado
    interessados litisconsorte nome ofendida ofendido outorgado outorgante paciente pacientes pacte
    pactes proc querelado querelante recda recdo recdos reclamada reclamado reclamante reclamantes
    recorrente recorrentes recorrida recorridas recorrido recorridos recte rectes representante
    reqda reqdo reqte reqtes requerente requerentes requerida requerido requeridos responsavel reu
    reus segurada segurado sentenciada sentenciado suscitado suscitante testemunha vitima
    """.split()
)

# Other fields for people; they count only with a colon or a bar.
PERSON_LABELS = frozenset(
    """
    aluna aluno atendente auditor auditora candidata candidato comprador compradora coordenador
    coordenadora curador curadora destinataria destinatario diretor diretora fiador fiadora
    funcionaria funcionario gerente inventariante locador locadora locataria locatario medica medico
    presidente proprietaria proprietario remetente secretaria secretario servidor servidora socia
    socio solicitante supervisor supervisora titular tutor tutora usuaria usuario vendedor vendedora
    """.split()
)

# In a party's name, they mean a company or a government.
PARTY_NOT_PEOPLE = frozenset(
    """
    administradora alegre alimentos america bank brasil brazil claro consultoria empreendimentos
    grosso group holding horizonte imobiliaria incorporadora internet mato motors net saude
    seguradora sistemas tecnologia telecom telefonica tim veiculos vivo
    """.split()
)

# Between a title and the name: "Deputados Federais", "Juiz de Direito Substituto".
TITLE_MODIFIERS = frozenset(
    """
    acordao adjunta adjunto adjuntos aposentada aposentado aposentados ar autarquico auxiliar chefe
    civil classista classistas convocada convocadas convocado convocados corregedor corregedora
    criminais decano designada designado direito distritais distrital distrito eleitorais eleitoral
    eminente esq estado estaduais estadual ex excelentissima excelentissimo fed federais federal
    fiscal geral judiciais judicial justica leiga leigo militar militares municipais originario
    plantonista plantonistas policia presidente publica publico regionais regional relator relatora
    republica revisor revisora seccional senhor senhora sorteado substituta substitutas substituto
    substitutos titular titulares togado trabalho tutelar tutelares uniao universitaria
    universitario universitarios vice
    """.split()
)

# Surnames that are also common words: a lowercase use elsewhere does not rule them out.
WORDS_ALSO_SURNAMES = frozenset(
    """
    alcantara amparo bispo bravo castelo ceu chaves coimbra cortes dores duque estrela ferro flores
    fonte fontes fortes gentil justo lago leao livramento longo luz manso mar maranhao mata milagres
    noronha parente parreira patrocinio paz pedra pena penha perpetuo pilar pontes prata preto
    quadros remedios rios rosas salvador severo socorro sol terra urbano vale valenca
    """.split()
)

# Places and institutions that are surnames right after a known name: "Josefa Brasil".
SURNAMES_ALSO_WORDS = frozenset(
    """
    brasil camara direito jardim monte ponte portugal serra vale
    """.split()
)

# First names that alone are more often a place or an ordinary word.
ALONE_NOT_GIVEN = frozenset(
    """
    angelica aparecida augusto aurora auxiliadora clemencia constancia domingos felicia florencia
    franklin gloria hudson iran israel jones jordana justino leopoldina lincoln luna magno mercedes
    natalia nazare neiva norma olga valdivia victoria vitoria washington
    """.split()
)

# Surnames that alone are more often a place or an ordinary word.
ALONE_NOT_FAMILY = frozenset(
    """
    agra amado anjos anunciacao arcoverde ascencao ascensao assis bandeira banhos barreira basso
    boas bomfim bonfim braga braganca branco bueno calado campos capanema carmo castanheira colombo
    conceicao cordova costa couto cruz delgado dourado encarnacao figueira florentino fontana franca
    franco frota galvao grau guerra holanda jesus justen lage lages laranjeira leal leite loyola
    macieira madeira malta matta merces morgado moro nascimento natividade nazareth neves nobre
    paixao palmeira paranagua passos pedreira penteado perdigao pertence pessoa piedade pimenta
    porto prado prestes purificacao quaresma ramos rego reis ribas rocha romano rosario sacramento
    sales salgueiro santos sardinha sobral soledade temporao toledo trindade valadares valente
    ventura viana vilas villas visitacao vitorio
    """.split()
)

# Streets, buildings and laws that take the name of a person: "Rua Dr. ...".
THINGS = frozenset(
    """
    aeroporto al alameda auditorio av avenida biblioteca colegio condominio creche edificio escola
    estadio estrada forum fundacao ginasio hospital instituto lei maternidade museu palacio pca
    penitenciaria ponte praca premio presidio rod rodovia rua teatro travessa tv viaduto vila
    """.split()
)

# Between the thing and its name: "Escola Municipal ...".
THING_ADJECTIVES = frozenset(
    """
    estadual federal municipal nacional publica publico regional
    """.split()
)

# "comarca de Raul Soares": the name after them and "de" is a town.
TOWN_NOUNS = frozenset(
    """
    cidade comarca comarcas distrito municipal municipio municipios prefeitura
    """.split()
)

# Particles of foreign surnames, only in lowercase: "Marco della Rocca".
FOREIGN_PARTICLES = frozenset(
    """
    dal del della der di van von
    """.split()
)

# Capitalized words that can stand right before a name: "Segundo Maria Prates".
OPENERS = frozenset(
    """
    com como conforme consoante contra e entre mas para perante por quando segundo
    """.split()
)

ARTICLES = frozenset(
    """
    a as es o os s
    """.split()
)

LOCATIVES = frozenset(
    """
    em na nas no nos
    """.split()
)

# Towns written like people. After a title or a label they are people.
TOWNS_LIKE_PEOPLE = frozenset(
    {
        ("bento", "goncalves"),
        ("conselheiro", "lafaiete"),
        ("duque", "de", "caxias"),
        ("ferraz", "de", "vasconcelos"),
        ("francisco", "beltrao"),
        ("governador", "valadares"),
        ("joao", "monlevade"),
        ("joao", "pessoa"),
        ("lauro", "de", "freitas"),
        ("pedro", "leopoldo"),
        ("teofilo", "otoni"),
        ("vitoria", "da", "conquista"),
    }
)

# Towns that open with a title.
TOWNS_LIKE_TITLES = frozenset(
    {
        ("conselheiro", "lafaiete"),
        ("coronel", "fabriciano"),
        ("governador", "valadares"),
        ("presidente", "epitacio"),
        ("presidente", "prudente"),
        ("presidente", "venceslau"),
        ("senador", "canedo"),
    }
)


def fold(text: str) -> str:
    """Lowercase without accents: 'JOSÉ' -> 'jose'."""
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(c for c in decomposed if not unicodedata.combining(c)).lower()
