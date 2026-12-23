/**
 * useReactionSearch — 反应搜索与分析共享逻辑。
 *
 * 统一 RoutePlanning / ChemistryPanel / Experiment 三个视图中的：
 * - 实时搜索建议（handleSearch）
 * - 分析执行（runAnalysis → POST /api/chemistry/analyze）
 * - 评分查询（scoreFor）
 *
 * @param {object} [options]
 * @param {number} [options.maxSuggestions=Infinity] - 搜索建议上限
 */
import { ref, computed, onScopeDispose } from 'vue'
import { search, analyze } from '../api/chemistry.js'

export function useReactionSearch({ maxSuggestions = Infinity } = {}) {
  const query = ref('')
  const loading = ref(false)
  const searching = ref(false)
  const searchResults = ref([])
  const result = ref(null)

  // ---- 分析结果派生状态 ----
  const reactions = computed(() => result.value?.reactions || [])
  const scored = computed(() => result.value?.scored || [])
  const compound = computed(() => result.value?.compound)
  const upstream = computed(() => result.value?.upstream || [])
  const downstream = computed(() => result.value?.downstream || [])
  const schemes = computed(() => result.value?.schemes || [])
  const error = computed(() => result.value?.error || null)

  // ---- 实时搜索建议 ----
  let timer
  let controller

  function dismissSuggestions() {
    clearTimeout(timer)
    controller?.abort()
    searchResults.value = []
    searching.value = false
  }

  onScopeDispose(dismissSuggestions)

  function handleSearch(event) {
    dismissSuggestions()
    const text = query.value.trim()
    if (!text || event?.isComposing || loading.value) return
    const request = new AbortController()
    controller = request
    searching.value = true
    timer = setTimeout(async () => {
      try {
        const data = await search({ q: text, type: 'all' }, request.signal)
        if (!request.signal.aborted && text === query.value.trim()) {
          searchResults.value = (data.items || []).slice(0, maxSuggestions)
        }
      } catch {
        // Suggestions are optional. The user can still submit the typed query.
      } finally {
        if (!request.signal.aborted) searching.value = false
      }
    }, 220)
  }

  // ---- 执行分析 ----
  // 成功返回分析数据，失败返回 null 并设置 result.error
  // options 会合并进请求体（如筛选条件 min_yield / max_steps / max_temperature / top_n）
  async function runAnalysis(target, options = {}) {
    const t = (target || query.value.trim() || '').trim()
    if (!t || loading.value) return null
    loading.value = true
    result.value = null
    dismissSuggestions()
    try {
      const d = await analyze({ query: t, ...options })
      result.value = d
      return d
    } catch (e) {
      result.value = { error: e.response?.data?.message || '分析失败' }
      return null
    } finally {
      loading.value = false
    }
  }

  // ---- 按 reaction_id 查找评分 ----
  function scoreFor(rid) {
    return scored.value.find(s => s.reaction_id === rid) || null
  }

  function clearResult() { result.value = null }

  return {
    query, loading, searching, searchResults, result,
    reactions, scored, compound, upstream, downstream, schemes, error,
    handleSearch, dismissSuggestions, runAnalysis, scoreFor, clearResult,
  }
}

/** 数字格式化：保留一位小数，非数字原样返回。 */
export function fmtScore(v) {
  return v != null ? (typeof v === 'number' ? v.toFixed(1) : v) : '?'
}
