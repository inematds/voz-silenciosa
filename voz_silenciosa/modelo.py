"""Classificador pequeno em numpy puro: regressão logística multiclasse (softmax).

Sem torch, sem rede, sem baixar nada. Treina em segundos na CPU.
"""
import numpy as np


class Softmax:
    def __init__(self, classes, passos=600, taxa=0.5, l2=1e-3, semente=0):
        self.classes, self.passos, self.taxa, self.l2, self.semente = classes, passos, taxa, l2, semente

    def _norm(self, X):
        return (X - self.media) / self.desvio

    def treinar(self, X, y):
        self.media = X.mean(0)
        self.desvio = X.std(0) + 1e-6
        Z = self._norm(X)
        rng = np.random.default_rng(self.semente)
        self.W = 0.01 * rng.standard_normal((Z.shape[1], self.classes))
        self.b = np.zeros(self.classes)
        Y = np.eye(self.classes)[y]
        for _ in range(self.passos):
            P = self._prob(Z)
            G = (P - Y) / len(Z)
            self.W -= self.taxa * (Z.T @ G + self.l2 * self.W)
            self.b -= self.taxa * G.sum(0)
        return self

    def _prob(self, Z):
        a = Z @ self.W + self.b
        a -= a.max(1, keepdims=True)
        e = np.exp(a)
        return e / e.sum(1, keepdims=True)

    def probabilidades(self, X):
        return self._prob(self._norm(np.atleast_2d(X)))

    def prever(self, X):
        return self.probabilidades(X).argmax(1)

    def salvar(self, caminho):
        np.savez(caminho, W=self.W, b=self.b, media=self.media, desvio=self.desvio)

    @classmethod
    def carregar(cls, caminho):
        d = np.load(caminho)
        m = cls(d["W"].shape[1])
        m.W, m.b, m.media, m.desvio = d["W"], d["b"], d["media"], d["desvio"]
        return m


def acerto(y, p):
    return float(np.mean(np.asarray(y) == np.asarray(p)))


def matriz_confusao(y, p, classes):
    m = np.zeros((classes, classes), dtype=int)
    for a, b in zip(y, p):
        m[a, b] += 1
    return m
