-- rc2_dissector.lua - faz o Wireshark entender o cabeçalho do nosso protocolo.
-- Instalação: copie este arquivo para a pasta de plugins Lua pessoais do Wireshark
--   (Ajuda > Sobre o Wireshark > Pastas > "Plugins Lua pessoais") e reinicie o Wireshark.
-- Filtros úteis:  rc2   |   rc2.tipo == 9 (ACKs)   |   rc2.tipo == 8 && rc2.seq == 100

local rc2 = Proto("rc2", "TP RC2 - Transferencia confiavel sobre UDP")

local tipos = { [1]="AUTH", [2]="LIST", [3]="GET", [4]="PUT", [5]="OK", [6]="ERRO",
                [7]="PRONTO", [8]="DATA", [9]="ACK", [10]="FIN", [11]="FIM",
                [12]="PING", [13]="PONG" }

local f_tipo  = ProtoField.uint8 ("rc2.tipo",     "Tipo",      base.DEC, tipos)
local f_seq   = ProtoField.uint32("rc2.seq",      "Sequencia", base.DEC)
local f_ack   = ProtoField.uint32("rc2.ack",      "ACK",       base.DEC)
local f_jan   = ProtoField.uint16("rc2.janela",   "Janela",    base.DEC)
local f_tam   = ProtoField.uint16("rc2.tamanho",  "Tamanho",   base.DEC)
local f_soma  = ProtoField.uint32("rc2.checksum", "Checksum",  base.HEX)
local f_dados = ProtoField.bytes ("rc2.dados",    "Dados")
rc2.fields = { f_tipo, f_seq, f_ack, f_jan, f_tam, f_soma, f_dados }

local CAB = 17

local function eh_rc2(buf)
  if buf:len() < CAB then return false end
  local tipo = buf(0, 1):uint()
  return tipo >= 1 and tipo <= 13 and buf(11, 2):uint() == buf:len() - CAB
end

local function dissecar(buf, pinfo, tree)
  pinfo.cols.protocol = "RC2"
  local tipo = buf(0, 1):uint()
  local t = tree:add(rc2, buf(), "TP RC2")
  t:add(f_tipo, buf(0, 1))
  t:add(f_seq,  buf(1, 4))
  t:add(f_ack,  buf(5, 4))
  t:add(f_jan,  buf(9, 2))
  t:add(f_tam,  buf(11, 2))
  t:add(f_soma, buf(13, 4))
  if buf:len() > CAB then t:add(f_dados, buf(CAB)) end
  pinfo.cols.info = string.format("%s seq=%d ack=%d janela=%d tamanho=%d",
      tipos[tipo] or tostring(tipo), buf(1, 4):uint(), buf(5, 4):uint(),
      buf(9, 2):uint(), buf(11, 2):uint())
  return buf:len()
end

function rc2.dissector(buf, pinfo, tree)
  if not eh_rc2(buf) then return 0 end
  return dissecar(buf, pinfo, tree)
end

local function heuristico(buf, pinfo, tree)
  if not eh_rc2(buf) then return false end
  dissecar(buf, pinfo, tree)
  return true
end

rc2:register_heuristic("udp", heuristico)
DissectorTable.get("udp.port"):add(5000, rc2)
DissectorTable.get("udp.port"):add(5001, rc2)
