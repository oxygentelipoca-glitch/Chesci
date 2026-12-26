import { describeCheck, paperLinks, pdfEvidenceLines, sourceLocation, statusLabel } from './routeEvidence.js'
import { describeFilters } from './planDraft.js'

export const labels = { ...statusLabel, unfiltered: '未设条件' }
export const warning = '按完整名称串联的是候选路径，未验证中间体的纯度、分离方式、条件兼容性或其他原料的可用性。'

export function showYield(bounds) {
  if (!bounds) return '暂无法估算'
  const fmt = n => (n > 0 && n < 0.01) ? '<0.01' : Number(n.toFixed(2))
  return bounds[0] === bounds[1] ? fmt(bounds[0]) + '%' : fmt(bounds[0]) + '–' + fmt(bounds[1]) + '%'
}

export function pathFilters(filters) {
  return describeFilters(filters).replace('最低收率', '最低估算总收率')
}

export function conditions(segment) {
  return segment.conditions_summary.map(c => [
    c.temperature, c.time, c.catalysts && '催化剂：' + c.catalysts, c.solvents && '溶剂：' + c.solvents,
  ].filter(Boolean).join(' · ')).filter(Boolean).join('；') || '温度、时间等条件未记录'
}

export function pathMarkdown(result, path) {
  const simulated = result.dataset === 'example' || path.contains_example
  const lines = [
    '# ' + (simulated ? '【模拟】' : '') + (path.junction ? '跨论文拼接候选路线' : '多步合成候选路线'),
    '', simulated ? '> 含模拟记录，仅供界面演示，不是实验依据。' : '> 数据来源：当前反应库。',
    '> ' + warning, '',
    '## ' + path.compounds.join(' → '), '',
    '- 筛选条件：' + pathFilters(result.filters),
    '- 串联记录：' + path.segments.length + ' 段（查找上限 ' + result.max_hops + ' 段）',
    '- 条件核对：' + labels[path.status],
    '- 估算总收率：' + showYield(path.yield_range) + (path.yield_status ? '（' + labels[path.yield_status] + '）' : ''),
    '- 估算按各段收率区间连乘，非实测；缺失、无法解析或多产物时不估算。',
  ]
  if (path.junction) {
    const splice = path.splice || result.splice
    if (result.profile) lines.push('- 实验室档案：' + result.profile.name + ' · 版本 ' + result.profile.revision)
    if (result.screening) {
      const { sources, examined, conflict, unknown, reasons } = result.screening
      lines.push('- 实验室自动拼接：仅核对已启用条件，未核实设备性能、物料用量或全部操作要求。',
        '', '## 筛选记录', '',
        `- 可用来源 ${sources} 个，核对 ${examined} 条组合：匹配 ${result.total}，冲突 ${conflict}，证据不足 ${unknown}。`)
      if (result.truncated) lines.push('- 已达到检索或展示上限；统计仅涵盖已核对的组合。')
      if (reasons.length) {
        lines.push('- 排除原因（每条组合只计一项主要原因）：')
        for (const r of reasons) lines.push(`  - ${r.count} 条 · ${labels[r.status]} · ${r.requirement}`)
      }
    }
    const cut = path.junction.split_after
    const ref = p => [p.title, p.file && !p.title.includes(p.file) && p.file,
      p.doi && 'DOI: ' + p.doi].filter(Boolean).join(' · ')
    const range = (a, b) => a === b ? a : a + '–' + b
    lines.push('', '## 拼接依据', '',
      '- 论文 A（第 ' + range(1, cut) + ' 段）：' + ref(splice.source_a),
      '- 衔接点：' + path.junction.intermediate + '（第 ' + cut + ' 段产物 → 第 ' + (cut + 1) + ' 段原料）',
      '- 论文 B（第 ' + range(cut + 1, path.segments.length) + ' 段）：' + ref(splice.source_b),
      '- 跨论文候选，并非任一原文已验证的完整路线。仅名称匹配，需核对结构、立体构型、盐型、纯度与条件兼容性。')
    if (!simulated && (!splice.source_a.doi || !splice.source_b.doi)) {
      lines.push('- 有来源缺少 DOI，按文件区分；请核实是否为不同文献。')
    }
  }
  if (result.truncated) lines.push('- 检索触及上限，结果不完整。')
  path.segments.forEach((s, i) => {
    lines.push('', '## 第 ' + (i + 1) + ' 段 · ' + s.input + ' → ' + s.output, '',
      ...(s.side ? ['- 来源分段：论文 ' + s.side] : []),
      '- 原记录：' + s.reactants.join(' + ') + ' → ' + s.products.join(' + '),
      '- 收率：' + (s.yield_ || '未记录'), '- 条件：' + conditions(s))
    if (s.other_inputs.length) lines.push('- 还需核对的原料：' + s.other_inputs.join('、'))
    for (const c of s.checks) lines.push('- ' + describeCheck(c))
    lines.push('- 出处：' + sourceLocation(s))
    for (const ref of paperLinks(s)) lines.push('- ' + ref.label + '：' + ref.url)
    for (const line of pdfEvidenceLines(s)) lines.push('- ' + line)
  })
  return lines.join('\n') + '\n'
}
