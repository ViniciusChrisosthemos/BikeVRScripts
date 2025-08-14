class ListaCircular:
    def __init__(self, capacidade):
        self.capacidade = capacidade
        self.lista = [None] * capacidade
        self.inicio = 0  # índice do elemento mais antigo
        self.tamanho = 0 # quantos elementos estão ocupados

    def add(self, valor):
        if self.tamanho < self.capacidade:
            # Adiciona no final lógico
            indice = (self.inicio + self.tamanho) % self.capacidade
            self.lista[indice] = valor
            self.tamanho += 1
        else:
            # Sobrescreve o mais antigo
            self.lista[self.inicio] = valor
            self.inicio = (self.inicio + 1) % self.capacidade

    def remove(self):
        """Remove o elemento mais antigo e retorna ele."""
        if self.tamanho == 0:
            return None
        valor = self.lista[self.inicio]
        self.lista[self.inicio] = None
        self.inicio = (self.inicio + 1) % self.capacidade
        self.tamanho -= 1
        return valor

    def valores(self):
        """Retorna uma lista com os valores válidos na ordem correta."""
        if self.tamanho == 0:
            return []
        elementos = []
        for i in range(self.tamanho):
            indice = (self.inicio + i) % self.capacidade
            elementos.append(self.lista[indice])
        return elementos
        
    def __len__(self):
        return self.tamanho

    def __repr__(self):
        if self.tamanho == 0:
            return "[]"
        elementos = []
        for i in range(self.tamanho):
            indice = (self.inicio + i) % self.capacidade
            elementos.append(self.lista[indice])
        return str(elementos)
