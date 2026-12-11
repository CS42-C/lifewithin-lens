"""Name pools for synthetic employees.

Names are combined at random. Any resemblance to a real person is coincidental.
Each pool holds first names and surnames that do not change with gender, so no
gender attribute is generated or stored.
"""

NAMES = {
    "PT": (
        ["Ana", "Beatriz", "Carolina", "Catarina", "Daniela", "Diana", "Filipa", "Helena", "Inês", "Joana",
         "Leonor", "Mafalda", "Margarida", "Maria", "Mariana", "Marta", "Patrícia", "Raquel", "Rita", "Sara",
         "Sofia", "Teresa", "Vera", "Andreia", "Cláudia", "Sónia", "Susana", "Tânia", "Lara", "Matilde",
         "André", "António", "Bruno", "Carlos", "Diogo", "Duarte", "Eduardo", "Fábio", "Filipe", "Gonçalo",
         "Hugo", "João", "Jorge", "José", "Luís", "Manuel", "Miguel", "Nuno", "Paulo", "Ricardo",
         "Rodrigo", "Sérgio", "Tiago", "Tomás", "Vasco", "Vítor", "Hélder", "Marco", "Henrique", "Afonso"],
        ["Silva", "Santos", "Ferreira", "Pereira", "Oliveira", "Rodrigues", "Martins", "Jesus", "Sousa", "Fernandes",
         "Gonçalves", "Gomes", "Lopes", "Marques", "Alves", "Almeida", "Ribeiro", "Pinto", "Carvalho", "Teixeira",
         "Moreira", "Correia", "Mendes", "Nunes", "Soares", "Vieira", "Monteiro", "Cardoso", "Rocha", "Neves",
         "Coelho", "Cruz", "Cunha", "Pires", "Ramos", "Reis", "Simões", "Antunes", "Matos", "Fonseca",
         "Machado", "Araújo", "Barbosa", "Tavares", "Lourenço", "Castro", "Figueiredo", "Azevedo", "Freitas", "Magalhães",
         "Pacheco", "Sá", "Brandão", "Valente", "Moura", "Leite", "Faria", "Barros", "Campos", "Quintas"],
    ),
    "ES": (
        ["Lucía", "María", "Paula", "Laura", "Marta", "Elena", "Carmen", "Sara", "Alba", "Irene",
         "Javier", "Carlos", "David", "Daniel", "Alejandro", "Pablo", "Sergio", "Jorge", "Álvaro", "Raúl"],
        ["García", "Martínez", "López", "Sánchez", "Pérez", "Gómez", "Martín", "Jiménez", "Ruiz", "Hernández",
         "Díaz", "Moreno", "Muñoz", "Álvarez", "Romero", "Navarro", "Torres", "Domínguez", "Vázquez", "Gil"],
    ),
    "FR": (
        ["Camille", "Chloé", "Léa", "Manon", "Julie", "Claire", "Élodie", "Sophie", "Pauline", "Mathilde",
         "Thomas", "Nicolas", "Julien", "Maxime", "Antoine", "Guillaume", "Romain", "Hugo", "Lucas", "Pierre"],
        ["Martin", "Bernard", "Dubois", "Durand", "Lefebvre", "Moreau", "Laurent", "Simon", "Michel", "Leroy",
         "Roux", "Bertrand", "Morel", "Fournier", "Girard", "Bonnet", "Dupont", "Lambert", "Fontaine", "Chevalier"],
    ),
    "DE": (
        ["Anna", "Laura", "Julia", "Lena", "Katharina", "Sarah", "Lisa", "Hannah", "Johanna", "Miriam",
         "Lukas", "Jonas", "Felix", "Maximilian", "Tobias", "Jan", "Florian", "Simon", "Moritz", "Niklas"],
        ["Müller", "Schmidt", "Schneider", "Fischer", "Weber", "Meyer", "Wagner", "Becker", "Schulz", "Hoffmann",
         "Koch", "Richter", "Klein", "Wolf", "Neumann", "Schwarz", "Zimmermann", "Braun", "Krüger", "Hartmann"],
    ),
    "IT": (
        ["Giulia", "Chiara", "Francesca", "Sara", "Martina", "Valentina", "Elisa", "Federica", "Alessia", "Silvia",
         "Marco", "Luca", "Andrea", "Matteo", "Alessandro", "Davide", "Simone", "Federico", "Lorenzo", "Stefano"],
        ["Rossi", "Russo", "Ferrari", "Esposito", "Bianchi", "Romano", "Colombo", "Ricci", "Marino", "Greco",
         "Bruno", "Gallo", "Conti", "De Luca", "Giordano", "Mancini", "Rizzo", "Lombardi", "Moretti", "Barbieri"],
    ),
    "NL": (
        ["Emma", "Sanne", "Lotte", "Anouk", "Fleur", "Iris", "Eva", "Femke", "Noor", "Lieke",
         "Daan", "Bram", "Thijs", "Jesse", "Sem", "Ruben", "Lars", "Stijn", "Joost", "Tim"],
        ["de Jong", "Jansen", "de Vries", "van den Berg", "van Dijk", "Bakker", "Janssen", "Visser", "Smit", "Meijer",
         "de Boer", "Mulder", "de Groot", "Bos", "Vos", "Peters", "Hendriks", "van Leeuwen", "Dekker", "Brouwer"],
    ),
    "BE": (
        ["Elise", "Louise", "Charlotte", "Marie", "Lien", "Hanne", "Amélie", "Margaux", "Nathalie", "Ellen",
         "Wout", "Pieter", "Arnaud", "Mathieu", "Jeroen", "Koen", "Olivier", "Bart", "Cédric", "Dries"],
        ["Peeters", "Maes", "Jacobs", "Mertens", "Willems", "Claes", "Goossens", "Wouters", "De Smet", "Dubois",
         "Lambert", "Dupont", "Hermans", "Lemmens", "Van Damme", "Michiels", "Janssens", "Desmet", "Leclercq", "Vermeulen"],
    ),
    "PL": (
        ["Anna", "Katarzyna", "Magdalena", "Agnieszka", "Joanna", "Aleksandra", "Natalia", "Karolina", "Monika", "Paulina",
         "Piotr", "Tomasz", "Krzysztof", "Paweł", "Michał", "Marcin", "Łukasz", "Kamil", "Jakub", "Mateusz"],
        ["Nowak", "Wójcik", "Kowalczyk", "Woźniak", "Mazur", "Krawczyk", "Kaczmarek", "Zając", "Król", "Wieczorek",
         "Pawlak", "Walczak", "Michalak", "Sikora", "Baran", "Duda", "Szewczyk", "Tomaszewicz", "Kubiak", "Wróbel"],
    ),
    "SE": (
        ["Emma", "Maja", "Ebba", "Elsa", "Klara", "Linnea", "Wilma", "Saga", "Ida", "Frida",
         "Erik", "Oscar", "Lucas", "William", "Hugo", "Axel", "Filip", "Viktor", "Isak", "Johan"],
        ["Andersson", "Johansson", "Karlsson", "Nilsson", "Eriksson", "Larsson", "Olsson", "Persson", "Svensson", "Gustafsson",
         "Pettersson", "Jonsson", "Lindberg", "Lindqvist", "Berg", "Holm", "Sandberg", "Ek", "Lund", "Nyström"],
    ),
}

LANGUAGE = {"PT": "pt", "ES": "es", "FR": "fr", "DE": "de", "IT": "it", "NL": "nl", "BE": "nl", "PL": "pl", "SE": "sv"}


def make_name(rng, nationality):
    firsts, lasts = NAMES[nationality]
    first = rng.choice(firsts)
    if nationality == "PT":
        # Portuguese convention: two surnames, the last one is used day to day.
        middle, last = rng.sample(lasts, 2)
        return first, f"{middle} {last}", f"{first} {last}"
    last = rng.choice(lasts)
    return first, last, f"{first} {last}"
