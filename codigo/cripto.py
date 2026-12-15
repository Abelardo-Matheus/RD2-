"""
cripto.py - Criptografia ponta a ponta (funcionalidade extra, inspirada no QUIC).

O QUIC cifra e autentica todo pacote com TLS 1.3 (AEAD). Aqui fazemos o mesmo com os DADOS do arquivo,
usando só a biblioteca padrão do Python:

  1) Chave da sessão: o cliente sorteia um número aleatório (nonce) de 16 bytes a cada conexão.
     Os dois lados calculam a chave com HMAC-SHA256(senha, nonce). A senha NUNCA viaja pela rede:
     o cliente manda só uma "prova" de que sabe a senha (outro HMAC), que o servidor confere.
  2) Cifrar: cada pacote é misturado (XOR) com um fluxo pseudoaleatório SHAKE-256(chave + seq).
     Quem não tem a chave vê só bytes sem sentido.
  3) Autenticar: no fim de cada pacote vai uma etiqueta de 16 bytes, HMAC-SHA256(chave, seq + cifrado).
     Se alguém alterar o pacote, a etiqueta não bate e o pacote é descartado (como um pacote corrompido).

Em produção seria usado AES-GCM ou ChaCha20-Poly1305 (o que o QUIC usa); a ideia é a mesma:
cifrar e autenticar cada pacote com uma chave que só os dois lados conhecem.
"""
import hashlib
import hmac
import os

ETIQUETA = 16          # bytes de autenticação no fim de cada pacote cifrado


def novo_nonce():
    """Número aleatório de 16 bytes, um por conexão (deixa a chave de cada sessão diferente)."""
    return os.urandom(16)


def prova_da_senha(senha, nonce):
    """Prova que o cliente sabe a senha, sem mandar a senha."""
    return hmac.new(senha.encode(), b"prova" + nonce, "sha256").hexdigest()


def prova_confere(senha, nonce, prova):
    return hmac.compare_digest(prova_da_senha(senha, nonce), prova)


class Cifra:
    def __init__(self, senha, nonce):
        self.chave_fluxo = hmac.new(senha.encode(), b"cifra" + nonce, "sha256").digest()
        self.chave_mac = hmac.new(senha.encode(), b"mac" + nonce, "sha256").digest()
        self.rejeitados = 0          # pacotes com etiqueta errada (alterados ou chave errada)
        self.exemplo = None          # (original, cifrado) do primeiro pacote, para mostrar na tela

    def _xor(self, seq, dados):
        fluxo = hashlib.shake_256(self.chave_fluxo + seq.to_bytes(4, "big")).digest(len(dados))
        n = int.from_bytes(dados, "big") ^ int.from_bytes(fluxo, "big")
        return n.to_bytes(len(dados), "big")

    def _etiqueta(self, seq, cifrado):
        return hmac.new(self.chave_mac, seq.to_bytes(4, "big") + cifrado, "sha256").digest()[:ETIQUETA]

    def cifrar(self, seq, dados):
        cifrado = self._xor(seq, dados)
        if self.exemplo is None:
            self.exemplo = (dados[:16], cifrado[:16])
        return cifrado + self._etiqueta(seq, cifrado)

    def decifrar(self, seq, pacote):
        """Devolve os dados originais, ou None se a etiqueta não conferir."""
        cifrado, etiqueta = pacote[:-ETIQUETA], pacote[-ETIQUETA:]
        if not hmac.compare_digest(self._etiqueta(seq, cifrado), etiqueta):
            self.rejeitados += 1
            return None
        return self._xor(seq, cifrado)

    def mostrar_exemplo(self):
        if self.exemplo:
            original, cifrado = self.exemplo
            print(f"  pacote 0 original: {original!r}")
            print(f"  pacote 0 cifrado : {cifrado!r}")
