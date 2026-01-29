# BlueSpy – PoC para gravar áudio de um dispositivo Bluetooth

![Script BlueSpy](resources/BlueSpy.png)

Este repositório contém a implementação de uma **prova de conceito (PoC)** para gravar e reproduzir áudio de um dispositivo Bluetooth **sem o conhecimento do usuário legítimo**.

O PoC foi demonstrado durante a palestra **BSAM: Seguridad en Bluetooth** na **RootedCON 2024**, em Madrid.

Ele foi projetado para conscientizar sobre o uso inseguro de dispositivos Bluetooth e sobre a necessidade de uma metodologia consistente para avaliações de segurança. Esse é o propósito do **BSAM – Bluetooth Security Assessment Methodology**, publicado pela Tarlogic e disponível [aqui](https://www.tarlogic.com/bsam/).

Esta prova de conceito explora a falha no cumprimento do [**controle BSAM-PA-05**](https://www.tarlogic.com/bsam/controls/bluetooth-pairing-without-interaction/) dentro da metodologia BSAM. Como consequência, o dispositivo permite o procedimento de pareamento sem exigir interação do usuário e expõe sua funcionalidade a qualquer agente dentro do alcance do sinal.

Mais informações em nosso [blog](https://www.tarlogic.com/blog/bluespy-spying-on-bluetooth-conversations/).

## Requisitos

O código é escrito em Python e foi testado com Python 3.11.8, mas utiliza principalmente ferramentas amplamente disponíveis em sistemas Linux.

O PoC utiliza as seguintes ferramentas:
+ `bluetoothctl`
+ `btmgmt`
+ `pactl`
+ `parecord`
+ `paplay`

Em distribuições Arch Linux, `bluetoothctl` e `btmgmt` podem ser instalados com o pacote `bluez-utils`, enquanto `pactl`, `parecord` e `paplay` estão disponíveis no pacote `libpulse`.

Para que o PoC funcione, é necessário ter uma instalação funcional da pilha Bluetooth BlueZ, disponível no pacote `bluez` em distribuições Arch Linux. Também é necessária uma instalação funcional de um servidor de áudio compatível com PulseAudio, como o PipeWire, para gravar e reproduzir áudio.

## Configuração

Certifique-se de que seu dispositivo seja capaz de funcionar como uma fonte de áudio, ou seja, que possua um microfone, e que seja detectável e conectável via Bluetooth.

Por exemplo, para ser detectável e conectável, os fones de ouvido utilizados durante a palestra devem estar fora do estojo de carregamento. Por padrão, eles só ativam o microfone quando estão nos ouvidos do usuário, embora essa configuração possa ser ajustada no aplicativo de configuração.

Além disso, certifique-se de que o dispositivo não esteja conectado a outro equipamento ou, alternativamente, que ele suporte múltiplas conexões.

## Execução

Primeiramente, o endereço do dispositivo deve ser descoberto utilizando uma ferramenta como o `bluetoothctl`:

$ bluetoothctl
[bluetooth]# scan on


Após o endereço do dispositivo ser descoberto, o script pode cuidar do restante:

$ python BlueSpy.py -a <endereço>


Nota: o script pode solicitar permissões de superusuário para modificar a configuração da sua instância **BlueZ** e pareá-la com o dispositivo remoto.

## Solução de Problemas

`BlueSpy.py` é o script principal que executa todas as etapas do processo. No entanto, se você encontrar problemas em alguma das fases, pode ser útil executá-las individualmente:

+ `pair.py` utiliza a ferramenta de linha de comando `btmgmt` para modificar a configuração do **BlueZ** e iniciar o processo de pareamento com o dispositivo remoto. Os comandos exatos utilizados estão na função `pair` dentro de `core.py`.
+ `connect.py` utiliza a ferramenta de linha de comando `bluetoothctl` para iniciar uma varredura rápida (necessária para o BlueZ) e estabelecer uma conexão com o dispositivo. Os comandos exatos utilizados estão na função `connect` dentro de `core.py`.
+ `just_record.py` utiliza as ferramentas de linha de comando `pactl` e `parecord` para localizar o dispositivo nas fontes de áudio do sistema (ele deve funcionar como microfone) e iniciar uma sessão de gravação. Os comandos exatos utilizados estão na função `record` dentro de `core.py`.
+ A função `playback` dentro de `core.py` executa o `paplay` para reproduzir o áudio capturado.

Se você encontrar problemas em qualquer uma das fases, examine os comandos em `core.py` e tente executá-los diretamente no terminal. Isso fornecerá mais informações sobre o que pode estar falhando.

## Referências

Se você tiver alguma dúvida sobre como o padrão Bluetooth funciona ou como avaliar a segurança de um dispositivo Bluetooth, consulte a página da metodologia BSAM:
+ [BSAM: Bluetooth Security Assessment Methodology](https://www.tarlogic.com/bsam/)

# blue
# blue
