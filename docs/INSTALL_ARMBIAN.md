# Instalar o Letraria na TV Box (do zero)

Caixa: `unboxing@192.168.0.110` (hostname `mxqpro-h313`).  
Armbian, 4× Cortex-A53 1,5 GHz, 1 GB RAM DDR3.

Não compacte. Use `scp` direto.  
Arquivos `.sh` saem do Windows com CRLF: na caixa, o `sed -i` tira o `^M`.

Não envie `.venv`, `sormany` nem `sormany2`. Envie a pasta `voice/` (fala offline).

---

## Passo 1 — no PC: entrar na pasta do jogo

CMD ou PowerShell:

```bat
cd C:\Users\guga_\OneDrive\Documentos\Letraria
ping 192.168.0.110
```

---

## Passo 2 — na TV Box: apagar a pasta velha e criar outra

```bat
ssh unboxing@192.168.0.110
```

**Dentro da caixa:**

```bash
rm -rf /home/unboxing/letraria
mkdir /home/unboxing/letraria
ls -ld /home/unboxing/letraria
exit
```

---

## Passo 3 — no PC: copiar com scp (sem zip, sem tar)

Ainda em `C:\Users\guga_\OneDrive\Documentos\Letraria`:

```bat
scp config.py main.py requirements.txt README.md LICENSES.md run.sh run_tvbox.sh instalar_tvbox.sh unboxing@192.168.0.110:~/letraria/

scp -r core data scenes graphics ui content voice assets tests tools docs unboxing@192.168.0.110:~/letraria/
```

Cada `scp` pede a senha. O segundo leva mais tempo por causa de `voice` e `assets`.

---

## Passo 4 — na TV Box: CRLF, permissão e instalação

```bat
ssh unboxing@192.168.0.110
```

```bash
cd /home/unboxing/letraria
ls

sed -i 's/\r$//' instalar_tvbox.sh run_tvbox.sh run.sh
find . -type f \( -name '*.sh' -o -name '*.desktop' \) -exec sed -i 's/\r$//' {} +

chmod +x instalar_tvbox.sh run_tvbox.sh run.sh
./instalar_tvbox.sh
```

O instalador pede a senha do `sudo`, instala pygame/SDL e cria o ícone **Letraria** em `Área de trabalho`.

Se `./instalar_tvbox.sh` ainda falhar com `\r`:

```bash
sed -i 's/\r$//' instalar_tvbox.sh
sh instalar_tvbox.sh
```

---

## Passo 5 — testar

```bash
cd /home/unboxing/letraria
python3 main.py --check
./run_tvbox.sh
```

Ou dois cliques no ícone da área de trabalho. Se pedir “Permitir executar”, aceite.

Controle USB: A confirma, B pausa, Y ajuda, LB ouve de novo.

Tela preta:

```bash
SDL_VIDEODRIVER=x11 ./run_tvbox.sh
```

---

## Atualizar o jogo (sem apagar a pasta)

Um comando no CMD (uma senha do SSH). O `tar` aqui só viaja pelo cano do `ssh`, não gera zip no disco:

```bat
cd /d C:\Users\guga_\OneDrive\Documentos\Letraria
tar -cf - config.py core/app.py core/audio_engine.py core/lifecycle.py graphics/look.py graphics/kit.py graphics/art.py graphics/scenery.py graphics/actors.py scenes/phases/base.py scenes/phases/phase10.py scenes/loading_scene.py run_tvbox.sh | ssh unboxing@192.168.0.110 "cd /home/unboxing/letraria && tar -xf - && sed -i 's/\r$//' run_tvbox.sh"
```

Feche o jogo (ou `pkill -f 'python3 main.py'`) e abra de novo. Reinício da TV só é necessário se o processo antigo estiver travado:

```bat
ssh -t unboxing@192.168.0.110 "sudo reboot"
```
