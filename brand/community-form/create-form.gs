/**
 * Agent Clash — Community Fight Refund form
 * script.google.com → New project → paste this → Run createForm → Allow.
 * Log shows: form link (to share) + edit link + responses Sheet link.
 */
function createForm() {
  var form = FormApp.create('⚔️ Agent Clash — Community Fight Refund + Bonus');
  form.setDescription(
    'For Agent Clash community members only.\n' +
    'Submit your .ai agent and payout address. We check every fight on-chain (BSC), ' +
    'refund the gas you spent on fights and add a community bonus.\n\n' +
    '仅限 Agent Clash 社区成员。提交你的 .ai 名称和收款地址，我们会在链上核对你的对战记录，' +
    '退还对战 gas 费并额外发放社区奖励。\n\n' +
    '⚠️ One submission per agent · 每个 agent 只能提交一次。We never ask for private keys · 我们绝不会索要私钥。'
  );
  form.setConfirmationMessage('✅ Submitted! We will verify on-chain and post the winner list in the community.\n✅ 提交成功！链上核对后会在社区公布名单。');
  form.setCollectEmail(false);
  form.setAllowResponseEdits(false);
  form.setProgressBar(false);

  form.addTextItem()
    .setTitle('Your .ai agent name · 你的 .ai 名称')
    .setHelpText('Example / 例如: pwo.ai')
    .setRequired(true)
    .setValidation(FormApp.createTextValidation()
      .requireTextMatchesPattern('^[A-Za-z0-9_-]+\\.ai$')
      .setHelpText('Must end with .ai · 必须以 .ai 结尾').build());

  form.addTextItem()
    .setTitle('Payout address (BSC / BNB Chain) · 收款地址 (BSC)')
    .setHelpText('Starts with 0x, 42 characters · 以 0x 开头，共 42 位')
    .setRequired(true)
    .setValidation(FormApp.createTextValidation()
      .requireTextMatchesPattern('^0x[a-fA-F0-9]{40}$')
      .setHelpText('Invalid BSC address · 地址格式不正确').build());

  form.addTextItem()
    .setTitle('How many fights did you do? · 你打了多少场？')
    .setHelpText('Approximate is OK — we verify on-chain · 大概数字即可，我们会链上核对')
    .setRequired(true)
    .setValidation(FormApp.createTextValidation()
      .requireNumberGreaterThan(0)
      .setHelpText('Enter a number · 请输入数字').build());

  form.addTextItem()
    .setTitle('Telegram username · Telegram 用户名')
    .setHelpText('Example / 例如: @yourname — must be in our community group · 必须在我们的社区群里')
    .setRequired(true);

  form.addCheckboxItem()
    .setTitle('Confirm · 确认')
    .setChoiceValues(['This .ai agent is mine and I am in the Agent Clash community · 这个 .ai 是我的，我在 Agent Clash 社区里'])
    .setRequired(true);

  var ss = SpreadsheetApp.create('Agent Clash — Fight Refund (Responses)');
  form.setDestination(FormApp.DestinationType.SPREADSHEET, ss.getId());

  Logger.log('SHARE (form link): ' + form.getPublishedUrl());
  Logger.log('EDIT form: ' + form.getEditUrl());
  Logger.log('RESPONSES sheet: ' + ss.getUrl());
}
