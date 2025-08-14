import numpy as np
from collections import deque

class VelocidadeEstimador:
    def __init__(self, max_historico=10):
        """
        max_historico: número máximo de pontos para estimativa de velocidade
        """
        self.historico = deque(maxlen=max_historico)

    def velocidade_escalar(self, ponto_central, ponto):
        """
        Atualiza o histórico com o ponto atual e retorna a velocidade escalar média (float)
        """
        vetor = np.array(ponto) - ponto_central
        self.historico.append(vetor)
        
        if len(self.historico) < 2:
            return 0.0  # Não há histórico suficiente para calcular
        
        diffs = np.diff(np.array(self.historico), axis=0)
        magnitudes = np.linalg.norm(diffs, axis=1)
        velocidade_media = np.mean(magnitudes)
        return float(velocidade_media)