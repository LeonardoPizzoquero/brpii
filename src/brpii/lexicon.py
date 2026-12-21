"""Common Brazilian first names and surnames, without accents and lowercase, used to tell a
person's name from any other run of capitalized words. Plus the words that introduce a
document or a name in Portuguese text."""

from __future__ import annotations

import unicodedata

FIRST_NAMES = frozenset(
    """
    abel abigail ada adao adelaide adelia adriana adriano agatha agnaldo agostinho aguinaldo
    alan alana alba alberto alceu alda aldo alessandra alessandro alexandra alexandre alexia
    alfredo alice aline alisson altair alvaro amanda amelia ana anderson andre andrea andreia
    andressa angela angelica anita antonia antonio aparecida aparecido ari ariane arlete armando
    arnaldo artur arthur augusto aurora barbara beatriz benedita benedito benicio benjamin bento
    bernardo betania bianca brenda breno bruna bruno caio camila camilo carla carlos carmem carmen
    carolina caroline cassia cassio catarina cecilia celia celso cesar charles cicero cintia clara
    clarice claudia claudio clea cleber cleide cleusa cristiane cristiano cristina dalva daniel
    daniela daniele danilo dario davi david debora denis denise diana diego dilma dirce diogo
    dolores domingos douglas dulce edilene edinaldo edite edna edson eduarda eduardo elaine
    elena eliana eliane elias elisa elisabete elizabete eloa eloisa elton elza emanuel emanuela
    emerson emilia emily enzo erica erick ester estela eunice eva evandro evelyn ezequiel fabiana
    fabiano fabio fabricio fatima felipe fernanda fernando filipe flavia flavio francisca
    francisco frederico gabriel gabriela gabriele gael geraldo gilberto gilmar gilson giovana
    giovanna giovanni gisele glaucia gloria graca graziela guilherme gustavo heitor helena helio
    heloisa henrique hugo iara igor ines iracema irene isaac isabel isabela isabella isadora
    isaias ivan ivani ivete ivone jackson jaime janaina janete jaqueline jefferson jessica joana
    joao joaquim joel jonas jonatas jordana jorge jose josefa josiane josue juan julia juliana
    juliano julio jussara karen karina kelly kevin laila lara larissa laura lauro leandro leila
    leonardo leticia levi lidia ligia lilian lorena lorenzo luan luana lucas lucia luciana
    luciano lucimar luis luisa luiz luiza luna maite manoel manuel manuela marcela marcelo marcia
    marcio marco marcos margarida maria mariana marilene marilia marina mario marisa marlene
    marli marta martin mateus matheus mauricio mauro mayara melissa michele miguel milena miriam
    moises monica murilo nadia natalia natan nathalia neide nelson ney nicolas nicole nilson
    nilton noah norma odete olga oliver olivia orlando osvaldo otavio pablo paula paulo pedro
    pietra pietro priscila rafael rafaela raimunda raimundo raquel raul rebeca regina reginaldo
    renan renata renato ricardo rita roberta roberto robson rodrigo rogerio romulo ronaldo rosa
    rosana rosangela rose rosemary ruan rubens ruth sabrina samuel sandra sara sarah sebastiao
    sergio severino silvana silvia simone sofia solange sonia sophia stefany suelen sueli tais
    tamires tania tatiana teresa thais thiago tiago valdir valentina valeria valter vanessa vera
    veronica vicente victor vilma vinicius virginia vitor vitoria viviane wagner waldir walter
    washington wellington wesley william willian wilson yago yasmin yuri zelia zilda
    """.split()
)

SURNAMES = frozenset(
    """
    abreu aguiar albuquerque alencar almeida alves amaral amorim andrade antunes aragao araujo
    arruda assis azevedo bandeira barbosa barreto barros batista bezerra borges braga branco
    brandao brito bueno cabral caldeira camargo campos cardoso carneiro carvalho castro cavalcante
    cavalcanti chagas coelho correia correa costa coutinho couto cruz cunha damasceno dantas dias
    domingues duarte esteves falcao farias faria fernandes ferraz ferreira figueiredo fonseca
    franca franco freitas frota furtado gama garcia gomes goncalves guedes guerra guimaraes
    henriques holanda jesus lacerda leal leite lemos lima lins lobo lopes loureiro lucena
    macedo machado magalhaes maia marinho marques martins matos medeiros meireles melo mendes
    mendonca menezes miranda monteiro moraes morais moreira mota moura muniz nascimento neves
    nogueira nunes oliveira pacheco paiva pereira peixoto pimentel pinheiro pinto pires portela
    porto prado queiroz ramos rangel rebelo rego reis ribeiro rocha rodrigues sales salgado
    sampaio santana santiago santos saraiva schmidt siqueira silva silveira simoes soares sousa
    souza tavares teixeira teles toledo torres valente vargas vasconcelos veiga viana vidal
    vieira xavier
    """.split()
)

PARTICLES = frozenset({"da", "de", "do", "das", "dos", "e", "d"})
GENERATIONAL = frozenset({"filho", "filha", "junior", "jr", "neto", "neta", "sobrinho", "segundo"})

# Words that start place names: a first name right after them is part of a place ("São Paulo").
PLACE_PREFIXES = frozenset(
    "sao santa santo santos rio vila jardim parque porto campo campos monte nova novo bom boa belo bela "
    "praia ilha lagoa serra vale ponte fazenda colegio escola hospital igreja rua avenida praca".split()
)

# Capitalized words that start sentences, businesses or institutions, never a person's name:
# "Drogaria Araujo" or "Ontem Silva" end in a surname but are not people.
NOT_NAME_STARTERS = frozenset(
    """
    ola oi bom boa prezado prezada prezados caro cara ontem hoje amanha agora depois entao porem mas
    obrigado obrigada atenciosamente favor por para com sem sobre segundo conforme como quando onde
    senhor senhora nome cliente paciente aluno aluna titular cadastro dados contato assunto ref
    banco loja lojas drogaria farmacia supermercado mercado padaria empresa grupo instituto
    universidade faculdade colegio escola hospital clinica igreja editora construtora auto posto
    casa casas condominio edificio residencial comercial fazenda sitio associacao cooperativa
    tribunal vara comarca justica estado lei leis norma prazo danos viacao navio ministerio
    prefeitura camara senado supremo superior conselho comissao juizo foro cartorio receita policia
    delegacia fundacao uniao municipio governo republica federal estadual municipal nacional juri
    um uma dois duas tres quatro cinco seis sete oito nove dez onze doze quinze vinte trinta cem mil
    """.split()
)

# Words after which a person's name names a thing: "Lei Maria da Penha", "Rodovia Castelo Branco".
NAMED_AFTER = frozenset(
    "lei rodovia avenida rua praca alameda travessa edificio condominio instituto fundacao escola colegio "
    "hospital ponte viaduto estadio aeroporto premio parque centro museu biblioteca teatro".split()
)

# Titles, roles and document words that sit next to names but are not part of them:
# "Relator Min. CELSO DE MELLO", "GABINETE DA DESEMBARGADORA MARIA IVATÂNIA".
ROLE_WORDS = frozenset(
    """
    sr sra srta dr dra min des rel exmo exma ministro ministra relator relatora revisor revisora vogal
    presidente vice desembargador desembargadora juiz juiza procurador procuradora promotor promotora
    defensor defensora advogado advogada oab secretario secretaria diretor diretora gerente gabinete
    autor autora reu apelante apelado apelada agravante agravado agravada impetrante impetrado
    requerente requerido requerida recorrente recorrido recorrida embargante embargado testemunha
    residente portador portadora brasileiro brasileira casado casada solteiro solteira divorciado
    divorciada viuvo viuva inscrito inscrita cpf rg cnpj ltda eireli sa me epp acordao voto processo
    solicitou solicita informa informou declara declarou requer requereu
    """.split()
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


def fold(text: str) -> str:
    """Lowercase without accents: 'JOSÉ' -> 'jose'."""
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(c for c in decomposed if not unicodedata.combining(c)).lower()
