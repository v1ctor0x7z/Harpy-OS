HARPY CORE • Recuperação e diagnóstico local

1. Se a tela gráfica parar, tente Ctrl+Alt+F3 e entre com sua conta.
   Se só o HDE falhar, escolha XFCE no seletor da tela de login.
2. Execute harpyctl boot e harpyctl doctor. Para identificar falhas de
   inicialização, consulte systemctl --failed e harpyctl logs.
   Para o boot anterior, use journalctl -b -1 -p warning --no-pager.
   No modo Live, o histórico pode desaparecer ao desligar.
3. Para falhas de rede, veja harpyctl network. Confira conexão, endereço,
   rota e DNS separadamente. Sem uma rota padrão IPv4, a verificação
   completa alerta mesmo se o host for intencionalmente offline ou IPv6.
4. Para conferir as políticas ativas, rode sudo harpyctl verify.
   Consulte journalctl -b -u harpy-core-health.service --no-pager.
   Não desative o firewall ou o AppArmor para silenciar um alerta.
5. Se o sistema não iniciar, tente o kernel anterior nas opções avançadas
   do GRUB, se disponível. Outra opção é iniciar uma mídia Live verificada
   e usar harpyctl storage. Não execute o instalador para tentar recuperar
   dados. Antes de qualquer reparo, preserve os dados e a chave LUKS.

O relatório JSON não inclui IPs, nomes de usuários, logs ou argumentos de
processos. Revise os logs e saídas de rede antes de compartilhar.
