/**
 * Cria o formulário de avaliação do Lupa (TG, FATEC Indaiatuba) no Google Forms.
 *
 * Como usar:
 *   1. Coloque os 3 prints (preview-critico.png, preview-alto.png, preview-baixo.png) na pasta do Drive
 *      "Lupa - Formulário de avaliação (TG)" (o ID está em PASTA_ID abaixo).
 *   2. Abra https://script.google.com > Novo projeto, apague o conteúdo, cole este arquivo inteiro e salve.
 *   3. Selecione a função criarFormulario e clique em Executar. Autorize (Formulários, Planilhas e Drive).
 *   4. Veja os links em "Registro de execução": link para responder (enviar às pessoas) e link de edição.
 */

const PASTA_ID = '1lSH5Z9RYw8DJ8CaxSUuXCE5vUmCi_MaH';
const TITULO = 'Avaliação do Lupa: telas de aviso de links';

const CONCORDANCIA = ['Discordo totalmente', 'Concordo totalmente'];

// Escala SUS (Brooke, 1996), adaptada ao português e ao Lupa. Itens ímpares positivos, pares negativos.
const SUS = [
  'Eu acho que gostaria de usar o Lupa com frequência.',
  'Eu achei o Lupa desnecessariamente complexo.',
  'Eu achei o Lupa fácil de usar.',
  'Eu acho que precisaria da ajuda de uma pessoa com conhecimentos técnicos para usar o Lupa.',
  'Eu achei que as várias funções do Lupa estão bem integradas.',
  'Eu achei que o Lupa apresenta muitas inconsistências.',
  'Eu imagino que a maioria das pessoas aprenderia a usar o Lupa rapidamente.',
  'Eu achei o Lupa muito complicado de usar.',
  'Eu me senti muito confiante com o Lupa.',
  'Eu precisaria aprender várias coisas antes de conseguir usar o Lupa.',
];

const TELAS = [
  { arquivo: 'preview-critico.png', nome: 'Tela A' },
  { arquivo: 'preview-alto.png', nome: 'Tela B' },
  { arquivo: 'preview-baixo.png', nome: 'Tela C' },
];

function criarFormulario() {
  const pasta = DriveApp.getFolderById(PASTA_ID);
  const imagens = TELAS.map(function (t) {
    const it = pasta.getFilesByName(t.arquivo);
    if (!it.hasNext()) throw new Error('Não encontrei ' + t.arquivo + ' na pasta do Drive. Envie os 3 prints antes de executar.');
    return it.next().getBlob();
  });

  const form = FormApp.create(TITULO);
  form.setDescription(
    'Pesquisa do Trabalho de Graduação "Lupa: encurtador de URLs com análise de segurança por hop", ' +
    'do curso de Análise e Desenvolvimento de Sistemas da FATEC Indaiatuba.\n\n' +
    'O Lupa é um encurtador de links que, antes de abrir um link, verifica se ele é perigoso (golpe, phishing) ' +
    'e mostra uma tela de aviso. Queremos saber se essas telas são fáceis de entender.\n\n' +
    'Leva cerca de 5 minutos. A participação é voluntária e anônima: não coletamos nome nem e-mail, ' +
    'e você pode parar a qualquer momento. As respostas serão usadas apenas de forma agregada no trabalho.'
  );
  form.setCollectEmail(false);
  form.setProgressBar(true);
  form.setAllowResponseEdits(false);
  form.setShowLinkToRespondAgain(false);
  form.setConfirmationMessage('Obrigado pela participação! Suas respostas foram registradas.');

  // 1. Consentimento
  const consentimento = form.addMultipleChoiceItem()
    .setTitle('Você concorda em participar desta pesquisa?')
    .setHelpText('Você precisa ter 18 anos ou mais. Nenhum dado pessoal identificável é coletado.')
    .setRequired(true);
  consentimento.setChoices([
    consentimento.createChoice('Sim, tenho 18 anos ou mais e concordo em participar', FormApp.PageNavigationType.CONTINUE),
    consentimento.createChoice('Não concordo', FormApp.PageNavigationType.SUBMIT),
  ]);

  // 2. Perfil
  form.addPageBreakItem().setTitle('Sobre você');
  escolha(form, 'Qual a sua faixa etária?', ['18 a 24 anos', '25 a 34 anos', '35 a 44 anos', '45 a 59 anos', '60 anos ou mais']);
  escolha(form, 'Qual a sua escolaridade?', ['Ensino fundamental', 'Ensino médio', 'Ensino superior em andamento', 'Ensino superior completo', 'Pós-graduação']);
  escolha(form, 'Você trabalha ou estuda na área de tecnologia (TI)?', ['Sim', 'Não']);
  escolha(form, 'Com que frequência você recebe links por WhatsApp, SMS ou e-mail?', ['Todos os dias', 'Algumas vezes por semana', 'Raramente', 'Nunca']);
  escolha(form, 'Você já recebeu uma mensagem de golpe com link (falso banco, falsa entrega, Pix, prêmio etc.)?', ['Sim', 'Não', 'Não sei']);
  escolha(form, 'Você já clicou em um link que depois descobriu ser golpe?', ['Sim', 'Não', 'Prefiro não responder']);
  form.addScaleItem()
    .setTitle('Como você avalia o seu conhecimento sobre golpes digitais?')
    .setBounds(1, 5).setLabels('Muito baixo', 'Muito alto').setRequired(true);

  // 3 a 5. Uma página por tela
  TELAS.forEach(function (t, i) {
    form.addPageBreakItem()
      .setTitle(t.nome + ' (' + (i + 1) + ' de 3)')
      .setHelpText('Imagine que você recebeu um link encurtado por WhatsApp e, ao clicar nele, o Lupa mostrou a tela abaixo antes de abrir o site.');
    form.addImageItem().setImage(imagens[i]).setTitle(t.nome).setAlignment(FormApp.Alignment.CENTER).setWidth(360);
    escolha(form, t.nome + ': para você, este link é:', ['Seguro', 'Arriscado, merece cuidado', 'Muito perigoso', 'Não sei']);
    escolha(form, t.nome + ': o que você faria?', ['Seguiria para o site', 'Voltaria sem abrir o site', 'Denunciaria o link', 'Não sei']);
    form.addScaleItem()
      .setTitle(t.nome + ': a tela deixa claro POR QUE o link recebeu esse aviso.')
      .setBounds(1, 5).setLabels(CONCORDANCIA[0], CONCORDANCIA[1]).setRequired(true);
    form.addParagraphTextItem().setTitle(t.nome + ': algo nesta tela ficou confuso? (opcional)');
  });

  // 6. SUS
  form.addPageBreakItem()
    .setTitle('Avaliação geral')
    .setHelpText('Pensando nas três telas que você viu, imagine usar o Lupa no dia a dia. Indique o quanto você concorda com cada frase. Não há resposta certa ou errada.');
  SUS.forEach(function (frase, i) {
    form.addScaleItem()
      .setTitle('SUS ' + (i + 1) + '. ' + frase)
      .setBounds(1, 5).setLabels(CONCORDANCIA[0], CONCORDANCIA[1]).setRequired(true);
  });

  // 7. Final
  form.addPageBreakItem().setTitle('Para terminar');
  escolha(form, 'Você usaria um encurtador de links que faz esse tipo de verificação antes de abrir o site?', ['Sim', 'Talvez', 'Não']);
  form.addParagraphTextItem().setTitle('Comentários ou sugestões (opcional)');

  // Planilha de respostas e organização na pasta
  const planilha = SpreadsheetApp.create('Respostas - ' + TITULO);
  form.setDestination(FormApp.DestinationType.SPREADSHEET, planilha.getId());
  DriveApp.getFileById(form.getId()).moveTo(pasta);
  DriveApp.getFileById(planilha.getId()).moveTo(pasta);
  try { form.setPublished(true); } catch (e) { Logger.log('Aviso: publique manualmente no Forms (botão Publicar). ' + e); }

  Logger.log('Link para RESPONDER (envie este): ' + form.getPublishedUrl());
  Logger.log('Link para EDITAR: ' + form.getEditUrl());
  Logger.log('Planilha de respostas: ' + planilha.getUrl());
}

function escolha(form, titulo, opcoes) {
  return form.addMultipleChoiceItem().setTitle(titulo).setChoiceValues(opcoes).setRequired(true);
}
