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
    '# ' + (simulated ? '【模拟】' : '') + '多步合成候选路线',
    '', simulated ? '> 含模拟记录，仅供界面演示，不是实验依据。' : '> 数据来源：当前反应库。',
    '> ' + warning, '',
    '## ' + path.compounds.join(' → '), '',
    '- 筛选条件：' + pathFilters(result.filters),
    '- 串联记录：' + path.segments.length + ' 段（查找上限 ' + result.max_hops + ' 段）',
    '- 条件核对：' + labels[path.status],
    '- 估算总收率：' + showYield(path.yield_range) + (path.yield_status ? '（' + labels[path.yield_status] + '）' : ''),
    '- 估算按各段收率区间连乘，非实测；缺失、无法解析或多产物时不估算。',
  ]
  if (result.truncated) lines.push('- 检索触及上限，结果不完整。')
  path.segments.forEach((s, i) => {
    lines.push('', '## 第 ' + (i + 1) + ' 段 · ' + s.input + ' → ' + s.output, '',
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
