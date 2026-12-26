<script setup>
import { computed, nextTick, ref, onMounted, onBeforeUnmount, watch } from 'vue'
import { useRoute, onBeforeRouteLeave } from 'vue-router'
import { useReactionSearch } from '../composables/useReactionSearch.js'
import UiIcon from '../components/UiIcon.vue'
import ReactionMap from '../components/ReactionMap.vue'
import LabSplice from '../components/LabSplice.vue'
import SplicePicker from '../components/SplicePicker.vue'
import MultiStepResults from '../components/MultiStepResults.vue'
import AnalysisReport from '../components/AnalysisReport.vue'
import ReactionSuggestions from '../components/ReactionSuggestions.vue'
import ReactionCard from '../components/ReactionCard.vue'
import RouteComparison from '../components/RouteComparison.vue'
import PlanDraft from '../components/PlanDraft.vue'
import { pdfEvidenceLines } from '../utils/routeEvidence.js'
import { describeFilters, draftContext } from '../utils/planDraft.js'
import ChemicalStructureEditor from '../components/ChemicalStructureEditor.vue'
import { searchPaths, confirmSciFinderImport, generateExperimentPlan, previewSciFinderImport } from '../api/chemistry.js'
import MainLayout from '../layouts/MainLayout.vue'

const {
  query, loading, searchResults, result, reactions,
  error,
  handleSearch, dismissSuggestions, runAnalysis, scoreFor,
} = useReactionSearch({ maxSuggestions: 40 })

const route = useRoute()
const automatic = ref(route.query.demo === 'lab' || route.query.mode === 'lab')
const labMode = computed(() => splicing.value && automatic.value)
const splicing = ref(automatic.value || route.query.mode === 'splice' || route.query.demo === 'splice')
const spliceDataset = ref(['splice','lab'].includes(route.query.demo) ? 'example' : 'library')
const spliceForm = ref(null)
const spliceIndex = ref(0)
const spliceRevision = ref(0)
const multi = ref(splicing.value || route.query.mode === 'multi' || route.query.demo === 'multistep')
const dataset = ref('library')
const maxHops = ref(3)
const minTotalYield = ref('')
const paths = ref(null)
const pathLoading = ref(false)
const pathError = ref('')
const pathPanel = ref(null)
const pathKey = ref('')
const busy = computed(() => loading.value || planLoading.value || pathLoading.value)
const targetInput = ref(null)
const constraintPanel = ref(null)
const resultPanel = ref(null)
const draftPanel = ref(null)
const exactProduct = ref(true)
const submitted = ref('')
const editedDraft = ref(false)
const importedProducts = ref([])
const chosenProduct = ref('')
const importResult = ref(null)
const activeRoute = ref(0)
const startingMaterial = ref('')
const minYield = ref('')
const maxTemperature = ref('')
const maxSteps = ref('')
const maxTimeHours = ref('')
const catalystRequirement = ref('any')
const solventRequirement = ref('any')
const workupRequirement = ref('any')
const catalystName = ref('')
const solventName = ref('')
const planLoading = ref(false)
const experimentPlan = ref(null)
const planContext = ref(null)
const documentType = ref('scifinder')
const importFile = ref(null)
const maxImportSchemes = ref(5)
const importLoading = ref(false)
const importConfirmLoading = ref(false)
const importPreview = ref(null)
const importError = ref('')
const importMessage = ref('')
const structureSmiles = ref('')
const importOpen = ref(false)
const editorOpen = ref(false)
const imports = ref(null)

async function toggleImports() {
  importOpen.value = !importOpen.value
  if (!importOpen.value) return
  editorOpen.value = false
  await nextTick()
  imports.value?.scrollIntoView({ block: 'nearest' })
}

function openPaperImport() {
  if (!importPreview.value && !importLoading.value) documentType.value = 'paper'
  if (!importOpen.value) toggleImports()
  else imports.value?.scrollIntoView({ block: 'nearest' })
}

function toggleEditor() {
  editorOpen.value = !editorOpen.value
  if (editorOpen.value) importOpen.value = false
}

function clearLimits() {
  if (multi.value) minTotalYield.value = ''
  else minYield.value = maxSteps.value = ''
  maxTemperature.value = maxTimeHours.value = catalystName.value = solventName.value = ''
  catalystRequirement.value = solventRequirement.value = workupRequirement.value = 'any'
}

function incomplete(reaction) {
  return !splitPreviewValue(reaction.reactants_text).length || !splitPreviewValue(reaction.products_text).length
}

const incompleteImportCount = computed(() => (importPreview.value?.reactions || []).filter(incomplete).length)

function fillTarget(name) {
  dismissSuggestions()
  query.value = name
  targetInput.value.focus()
}

function setDataset(value) {
  dismissSuggestions()
  dataset.value = value
  paths.value = null
  pathError.value = ''
}

function resetSplice(source) {
  spliceDataset.value = source
  spliceForm.value = null
  spliceRevision.value++
  paths.value = null
  pathError.value = ''
  importOpen.value = false
}

function chooseSpliceMode(auto) {
  if (automatic.value === auto) return
  automatic.value = auto
  resetSplice(spliceDataset.value)
}

function setMode(value, splice = false) {
  dismissSuggestions()
  if (splicing.value !== splice) resetSplice('library')
  splicing.value = splice
  multi.value = value
  editorOpen.value = false
}

function fillExample() {
  setDataset('example')
  importOpen.value = false
  startingMaterial.value = '苯甲醇'
  query.value = '肉桂酸'
  if (maxTemperature.value === '') maxTemperature.value = 80
  targetInput.value?.scrollIntoView({ block: 'center' })
}

function analyzeExample() {
  if (multi.value) fillExample()
  else useDemoCase()
  startAnalysis()
}

function openDirect() {
  setMode(false)
  exactProduct.value = true
  targetInput.value.scrollIntoView({ block: 'center' })
}

function applyImportedProduct() {
  if (!chosenProduct.value) return
  exactProduct.value = true
  setDataset('library')
  importOpen.value = false
  fillTarget(chosenProduct.value)
  targetInput.value.scrollIntoView({ block: 'center' })
}

function clearImport() {
  importPreview.value = null
  importedProducts.value = []
  chosenProduct.value = ''
  importError.value = ''
  importMessage.value = ''
}

function canReplaceDraft() {
  return !editedDraft.value || window.confirm('草案有尚未导出的修改。继续将覆盖这些内容，确认继续吗？')
}

onBeforeRouteLeave(canReplaceDraft)

function warnBeforeUnload(event) {
  event.preventDefault()
  event.returnValue = true
}
watch(editedDraft, dirty => {
  if (dirty) window.addEventListener('beforeunload', warnBeforeUnload)
  else window.removeEventListener('beforeunload', warnBeforeUnload)
})
onBeforeUnmount(() => window.removeEventListener('beforeunload', warnBeforeUnload))

const rankedReactions = computed(() => {
  if (Array.isArray(result.value?.filter_matches?.items)) {
    return result.value.filter_matches.items
  }
  const scoreByReaction = new Map(
    (result.value?.scored || []).map(score => [score.reaction_id, score.total])
  )
  return [...reactions.value].sort((a, b) =>
    (scoreByReaction.get(b.id) ?? -1) - (scoreByReaction.get(a.id) ?? -1)
  )
})

function decision(reaction) {
  if (reaction.exact) return { status: 'met', label: '满足' }
  if (reaction.checks.some(check => check.status === 'conflict')) return { status: 'conflict', label: '冲突' }
  return { status: 'unknown', label: '证据不足' }
}

function focusRoute(index) {
  activeRoute.value = index
  const card = document.getElementById('reaction-' + rankedReactions.value[index].id)
  card?.focus({ preventScroll: true })
  card?.scrollIntoView({ block: 'start' })
}

function useDemoCase() {
  dismissSuggestions()
  exactProduct.value = true
  startingMaterial.value = '苯甲醛'
  query.value = '肉桂酸'
}

if (route.query.demo === 'cinnamic-acid') useDemoCase()
if (!splicing.value && route.query.demo === 'multistep') fillExample()

function analyzeStructure(smiles) {
  const target = String(smiles || '').trim()
  if (!target || busy.value) return
  query.value = target
  exactProduct.value = true
  startAnalysis()
}

function selectSciFinderFile(event) {
  importFile.value = event.target.files?.[0] || null
  clearImport()
}

function joinPreviewValue(value) {
  if (Array.isArray(value)) return value.join('; ')
  return value == null ? '' : String(value)
}

function splitPreviewValue(value) {
  return String(value || '').split(/[\n;；]+/).map(item => item.trim()).filter(Boolean)
}

async function previewSciFinder() {
  clearImport()
  if (!importFile.value) {
    importError.value = '请先选择 PDF 文件。'
    return
  }
  if (importFile.value.size > 20 * 1024 * 1024) {
    importError.value = 'PDF 文件不能超过 20 MB。'
    return
  }

  importLoading.value = true
  importPreview.value = null
  try {
    const data = await previewSciFinderImport(importFile.value, Number(maxImportSchemes.value) || 5, documentType.value)
    importPreview.value = {
      ...data,
      reactions: (data.reactions || []).map(reaction => ({
        ...reaction,
        reactants_text: joinPreviewValue(reaction.reactants),
        products_text: joinPreviewValue(reaction.products),
        yield_text: joinPreviewValue(reaction.yield),
        temperature_text: joinPreviewValue(reaction.conditions?.temperature),
        time_text: joinPreviewValue(reaction.conditions?.time),
        source_text: joinPreviewValue(reaction.source),
        resourceFields: Object.fromEntries(['equipment','reagents','solvents','catalysts'].map(
          key => [key, joinPreviewValue(reaction.conditions?.[key])])),
      })),
    }
  } catch (e) {
    importError.value = e.response?.data?.message || 'PDF 提取失败，请检查登录状态和服务器配置。'
  } finally {
    importLoading.value = false
  }
}

async function confirmImport() {
  if (!importPreview.value?.reactions?.length || incompleteImportCount.value || importConfirmLoading.value) return
  importConfirmLoading.value = true
  importError.value = ''
  importMessage.value = ''
  try {
    const preview = importPreview.value
    const payload = {
      source_sha256: preview.source_sha256,
      file_name: preview.file_name,
      page_count: preview.page_count,
      model: preview.model,
      schemes: preview.schemes,
      reactions: preview.reactions.map(reaction => ({
        ...reaction,
        reactants: splitPreviewValue(reaction.reactants_text),
        products: splitPreviewValue(reaction.products_text),
        yield: reaction.yield_text.trim() || null,
        source: reaction.source_text.trim() || null,
        conditions: {
          ...(reaction.conditions || {}),
          ...Object.fromEntries(Object.entries(reaction.resourceFields).map(([k, v]) => [k, splitPreviewValue(v)])),
          temperature: reaction.temperature_text.trim() || '',
          time: reaction.time_text.trim() || '',
        },
      })),
    }
    const imported = await confirmSciFinderImport(payload)
    if (labMode.value && spliceDataset.value === 'library') {
      // Refresh results on the next search without losing lab settings.
      paths.value = null
      pathError.value = ''
    } else if (splicing.value) {
      resetSplice('library')
      importOpen.value = true
    } else if (!imported.duplicate) paths.value = null
    importedProducts.value = imported.products || []
    chosenProduct.value = importedProducts.value[0] || ''
    importPreview.value = null
    importMessage.value = imported.duplicate
      ? '这个 PDF 已经导入过。'
      : `导入完成：${imported.schemes_imported} 个方案，${imported.reactions_imported} 条反应。`
    await nextTick()
    importResult.value?.scrollIntoView({ block: 'nearest' })
  } catch (e) {
    importError.value = e.response?.data?.message || '导入失败，请核对数据后重试。'
  } finally {
    importConfirmLoading.value = false
  }
}

const constraints = computed(() => ({
  exact_product: exactProduct.value,
  starting_material: startingMaterial.value.trim() || undefined,
  min_yield: minYield.value !== '' ? Number(minYield.value) : undefined,
  max_temperature: maxTemperature.value !== '' ? Number(maxTemperature.value) : undefined,
  max_steps: maxSteps.value !== '' ? Number(maxSteps.value) : undefined,
  max_time_hours: maxTimeHours.value !== '' ? Number(maxTimeHours.value) : undefined,
  catalyst: catalystRequirement.value,
  solvent: solventRequirement.value,
  workup: workupRequirement.value,
  catalyst_name: catalystName.value.trim() || undefined,
  solvent_name: solventName.value.trim() || undefined,
}))

const pathRequest = computed(() => {
  if (labMode.value) return { ...spliceForm.value, dataset: spliceDataset.value }
  const { exact_product, max_steps, min_yield, starting_material, ...fields } = constraints.value
  const inputs = splicing.value
    ? { ...spliceForm.value, dataset: spliceDataset.value }
    : { starting_material, query: query.value.trim(), dataset: dataset.value, max_hops: maxHops.value }
  return {
    ...fields, ...inputs,
    min_yield: minTotalYield.value !== '' ? Number(minTotalYield.value) : undefined,
  }
})
const pathOutdated = computed(() => pathKey.value !== JSON.stringify(pathRequest.value))

const limitSummary = computed(() => {
  const active = multi.value ? pathRequest.value : constraints.value
  const text = describeFilters(active)
  if (text === '未设置') return ''
  return multi.value ? text.replace('最低收率', '最低估算总收率') : text
})

// Only the self-contained example may run on arrival. Real searches stay explicit.
onMounted(() => {
  if (!splicing.value && route.query.demo === 'multistep') findPaths(false)
})

async function findPaths(reveal = true) {
  dismissSuggestions()
  pathKey.value = JSON.stringify(pathRequest.value)
  pathLoading.value = true
  spliceIndex.value = 0
  pathError.value = ''
  paths.value = null
  try {
    paths.value = await searchPaths(pathRequest.value)
  } catch (err) {
    pathError.value = err.response?.data?.message || '检索失败，请检查输入或稍后重试。'
  } finally {
    pathLoading.value = false
    await nextTick()
    if (reveal && !pathOutdated.value && pathPanel.value?.getBoundingClientRect().top > window.innerHeight * .55) {
      pathPanel.value.scrollIntoView({ block: 'start' })
    }
  }
}

const requestKey = computed(() => JSON.stringify([query.value.trim(), constraints.value]))
const outdated = computed(() => Boolean(result.value && submitted.value !== requestKey.value))
const appliedFilters = computed(() => describeFilters(result.value?.filter_matches?.filters))

async function startAnalysis(reveal = true) {
  const target = query.value.trim()
  if (busy.value || (splicing.value ? !spliceForm.value : !target)) return
  const invalid = !labMode.value && constraintPanel.value.querySelector('input:invalid')
  if (invalid) {
    constraintPanel.value.open = true
    invalid.reportValidity()
    return
  }
  if (!importLoading.value && !importConfirmLoading.value) importOpen.value = false
  if (multi.value) return findPaths(reveal)
  if (!canReplaceDraft()) return
  editedDraft.value = false
  activeRoute.value = 0
  experimentPlan.value = null
  submitted.value = requestKey.value
  await runAnalysis(target, constraints.value)
  await nextTick()
  if (submitted.value === requestKey.value) resultPanel.value?.scrollIntoView({ block: 'start' })
}

async function createPlan(reaction) {
  const analysis = result.value
  if (!analysis || planLoading.value || outdated.value || !canReplaceDraft()) return
  editedDraft.value = false
  const context = draftContext(analysis, reaction)
  planContext.value = context
  activeRoute.value = rankedReactions.value.findIndex(item => item.id === reaction.id)
  planLoading.value = true
  experimentPlan.value = null
  try {
    const literatureContext = [context.source, ...context.links.map(link => `${link.label} ${link.url}`)].join('\n')
    const draft = await generateExperimentPlan({
      compound: { name: context.target, starting_material: context.start },
      route: {
        name: reaction.reaction_type || reaction.literature_title || `反应 ${reaction.id}`,
        type: reaction.reaction_type || '未提供',
        equation: reaction.equation_zh || reaction.equation || `${reaction.reactants_zh || reaction.reactants_text || ''} → ${reaction.products_zh || reaction.products_text || ''}`,
        yield: reaction.yield_ || '未提供',
        catalyst: (reaction.conditions_summary || []).map(c => c.catalysts).filter(Boolean).join('；') || '未提供',
        solvent: (reaction.conditions_summary || []).map(c => c.solvents).filter(Boolean).join('；') || '未提供',
        temperature: (reaction.conditions_summary || []).map(c => c.temperature).filter(Boolean).join('；') || '未提供',
        time: (reaction.conditions_summary || []).map(c => c.time).filter(Boolean).join('；') || '未提供',
        literature_title: reaction.literature_title || '',
      },
      literature_context: literatureContext,
      extra_instructions: [
        `起始原料：${context.start}。选定的数据库反应编号：${context.reactionId}。`,
        `用户设置的实验室约束：${context.filters}。`,
        ...(context.checks.length ? [`系统逐项核对：${context.checks.join('；')}`] : []),
        '请对照记录标出满足、冲突及缺乏证据的条件。筛选阈值仅为用户要求，不能用作实验测量值。缺失的条件或出处标为需查证。',
      ].join('\n'),
    })
    if (result.value === analysis) experimentPlan.value = draft
  } catch (e) {
    if (result.value === analysis) {
      experimentPlan.value = { error: e.response?.data?.message || '方案生成失败，请稍后重试。' }
    }
  } finally {
    planLoading.value = false
    await nextTick()
    draftPanel.value?.scrollIntoView({ block: 'start' })
  }
}
</script>

<template>
  <MainLayout>
    <div class="rp-root">
      <header class="page-intro planner-title">
        <h1>合成路线规划</h1>
        <div class="tools">
          <button v-if="!multi" type="button" class="action" :aria-expanded="editorOpen" aria-controls="drawing" @click="toggleEditor">
            <UiIcon name="pen" :size="16" />结构绘图
          </button>
          <button type="button" class="action" :aria-expanded="importOpen" aria-controls="import-area" @click="toggleImports">
            <UiIcon name="import" :size="17" />{{ importLoading ? '提取中…' : importPreview ? '校对 PDF' : '导入 PDF' }}
          </button>
        </div>
      </header>
      <div class="input-panel" @keydown.esc="dismissSuggestions">
        <div class="planner-head">
          <div class="planner-mode" aria-label="规划方式" role="group">
            <button type="button" :aria-pressed="!multi" :disabled="busy" @click="setMode(false)">直接反应</button>
            <button type="button" :aria-pressed="multi && !splicing" :disabled="busy" @click="setMode(true)">多步合成</button>
            <button type="button" :aria-pressed="splicing" :disabled="busy" @click="setMode(true, true)">跨论文拼接</button>
          </div>
          <div class="demo-row" v-if="splicing">
            <template v-if="spliceDataset === 'example'">
              <span class="sim"><UiIcon name="flask" :size="15" />模拟数据</span>
              <button :disabled="busy" type="button" @click="resetSplice('library')">切回当前反应库</button>
            </template>
            <template v-else>
              <span><UiIcon name="database" :size="15" />当前反应库</span>
              <button :disabled="busy" type="button" @click="resetSplice('example')">查看拼接示例</button>
            </template>
          </div>
          <div class="demo-row" v-else-if="multi && dataset === 'example'">
            <span class="sim"><UiIcon name="flask" :size="15" />模拟数据</span>
            <button :disabled="busy" type="button" @click="setDataset('library')">切回当前反应库</button>
          </div>
          <div class="demo-row" v-else>
            <span><UiIcon name="database" :size="15" />当前反应库</span>
            <button v-if="multi" :disabled="busy" type="button" @click="fillExample">填入多步模拟案例</button>
            <button v-else :disabled="busy" type="button" @click="useDemoCase">填入案例</button>
          </div>
        </div>
        <div class="splice-mode" v-if="splicing" role="group" aria-label="拼接方式">
          <button type="button" :aria-pressed="!automatic" :disabled="busy" @click="chooseSpliceMode(false)">手动选论文</button>
          <button type="button" :aria-pressed="automatic" :disabled="busy" @click="chooseSpliceMode(true)">按实验室条件自动拼接</button>
        </div>
        <LabSplice v-if="labMode" :key="'lab-' + spliceRevision" v-model="spliceForm" :dataset="spliceDataset"
          :initial-start="startingMaterial" :initial-target="query" :busy="busy" @import="openPaperImport"
          @ready="startAnalysis(false)" @submit="startAnalysis()" />
        <SplicePicker v-else-if="splicing" :key="spliceRevision" v-model="spliceForm" :dataset="spliceDataset"
          :retained="pathOutdated ? [] : paths?.routes[spliceIndex]?.segments || []"
          :busy="busy" @ready="startAnalysis(false)" @submit="startAnalysis" @demo="resetSplice('example')"
          @import="openPaperImport" />
        <div v-else class="ip-search" :class="{ chained: multi }">
          <label class="field">
            <span>起始原料</span>
            <input v-model="startingMaterial" maxlength="200" :placeholder="multi ? '完整原料名（可选）' : '例如：苯甲醛（可选）'" />
          </label>
          <UiIcon class="direction" name="arrow" :size="21" />
          <label class="field">
            <span>目标产物</span>
            <input ref="targetInput" v-model="query" maxlength="500" @keydown.enter="!$event.isComposing && startAnalysis()"
              @input="(!multi || dataset === 'library') && handleSearch($event)" :placeholder="multi ? '例如：肉桂酸' : '例如：肉桂酸或 CAS 号'" />
          </label>
          <label v-if="multi" class="field depth">
            <span>最多串联</span>
            <select v-model.number="maxHops" :disabled="busy">
              <option v-for="n in [2,3,4,5]" :key="n" :value="n">{{ n }} 段</option>
            </select>
          </label>
          <button class="action primary search-btn" @click="startAnalysis()" :disabled="busy || !query.trim()">
            <UiIcon name="search" />{{ multi ? (pathLoading ? '检索中…' : '查找多步路线') : (loading ? '分析中...' : '开始分析') }}
          </button>
        </div>
        <ReactionSuggestions :items="searchResults" @select="fillTarget" @dismiss="dismissSuggestions" />
        <div v-if="!labMode" class="options">
          <label v-if="!multi" class="matching">
            <input v-model="exactProduct" type="checkbox" />精确匹配产物
          </label>
          <details class="constraint-panel" ref="constraintPanel">
            <summary>
              <UiIcon name="filter" :size="17" />实验室条件筛选
              <UiIcon name="down" :size="15" />
              <span v-if="limitSummary" class="current-limits">{{ limitSummary }}</span>
            </summary>
          <div class="constraint-grid">
            <label v-if="multi" class="field"><span>最低估算总收率 (%)</span><input v-model="minTotalYield" type="number" min="0" max="100" step="any" placeholder="不限" /></label>
            <label v-else class="field"><span>最低收率 (%)</span><input v-model="minYield" type="number" min="0" max="100" step="any" placeholder="不限" /></label>
            <label class="field"><span>最高温度 (°C)</span><input v-model="maxTemperature" type="number" min="-100" max="1000" step="any" placeholder="不限" /></label>
            <label v-if="!multi" class="field"><span>最多反应步骤</span><input v-model="maxSteps" type="number" min="1" max="20" placeholder="不限" /></label>
            <label class="field"><span>最长单段时间 (小时)</span><input v-model="maxTimeHours" type="number" min="0" max="1000" step="any" placeholder="不限" /></label>
            <label class="field"><span>催化剂关键词</span><input v-model="catalystName" maxlength="200" placeholder="如 Piperidine" /></label>
            <label class="field"><span>溶剂关键词</span><input v-model="solventName" maxlength="200" placeholder="如 Water" /></label>
            <label class="field"><span>催化剂要求</span><select v-model="catalystRequirement"><option value="any">不限</option><option value="with">需有催化剂记录</option></select></label>
            <label class="field"><span>溶剂要求</span><select v-model="solventRequirement"><option value="any">不限</option><option value="with">需有溶剂记录</option></select></label>
            <label class="field"><span>后处理要求</span><select v-model="workupRequirement"><option value="any">不限</option><option value="with">需有后处理记录</option></select></label>
          </div>
          <button class="clear-limits" type="button" @click="clearLimits">清空筛选条件</button>
          <p v-if="multi" class="constraint-note">每段对应一条反应记录，可能包含多个操作步骤。总收率按各段记录连乘估算，其他条件逐段核对。缺少证据不计为满足。</p>
          <p v-else class="constraint-note">起始原料按反应物名称或 SMILES 匹配。这里只展示直接反应；需要串联中间产物时，请选择多步合成。</p>
          </details>
        </div>
        <section v-show="!multi && editorOpen" id="drawing" class="structure-panel">
          <h3>化学结构绘图</h3>
          <p class="structure-intro">绘制原子和键后可导出 SVG，或用生成的 SMILES 搜索路线。结构匹配目前要求 SMILES 与数据库记录一致。</p>
          <ChemicalStructureEditor v-model:smiles="structureSmiles" @use-smiles="analyzeStructure" />
        </section>
      </div>
      <section v-show="importOpen" ref="imports" id="import-area" class="scifinder-import">
          <div class="import-heading">
            <div>
              <h3>从 PDF 导入反应</h3>
              <p>PDF 文本会发送给服务器配置的 LLM 服务提取；文件本身不会保存在服务器。提取后先校对，再写入共享反应数据库。</p>
            </div>
            <button type="button" aria-label="收起导入区" class="close-tool" @click="importOpen = false"><UiIcon name="close" /></button>
          </div>
          <div class="import-controls">
            <label class="field"><span>文档类型</span><select v-model="documentType" :disabled="importLoading || importConfirmLoading" @change="clearImport"><option value="scifinder">SciFinder 导出</option><option value="paper">期刊论文</option></select></label>
            <label class="field import-file"><span>PDF 文件（最大 20 MB）</span><input type="file" :disabled="importLoading || importConfirmLoading" accept="application/pdf,.pdf" @change="selectSciFinderFile" /></label>
            <label v-if="documentType === 'scifinder'" class="field scheme-limit"><span>提取 Scheme 数</span><input v-model.number="maxImportSchemes" type="number" min="1" max="20" /></label>
            <button class="import-button" type="button" :disabled="importLoading || importConfirmLoading || !importFile" @click="previewSciFinder">
              {{ importLoading ? '正在提取…' : '提取并预览' }}
            </button>
          </div>
          <p v-if="importPreview" class="import-summary">{{ importPreview.file_name }} · {{ importPreview.reactions.length }} 条反应<template v-if="importPreview.document_type !== 'paper'"> · 已处理 {{ importPreview.selected_scheme_count }}/{{ importPreview.total_scheme_count }} 个 Scheme</template> · {{ importPreview.page_count }} 页 · 模型 {{ importPreview.model }}<template v-if="importPreview.failed_schemes"> · {{ importPreview.failed_schemes }} 个 Scheme 提取失败</template></p>
          <p v-for="warning in importPreview?.warnings || []" :key="warning" class="import-notice">{{ warning }}</p>
          <p v-if="importPreview?.review_notice" class="import-notice">{{ importPreview.review_notice }}</p>
          <p v-if="importPreview?.reactions_truncated" class="import-notice">预览反应数已达到 500 条上限；本次只包含前 500 条。</p>
          <p v-if="incompleteImportCount" class="import-notice">{{ incompleteImportCount }} 条反应缺少反应物或产物信息，请补全标记的字段后再导入。</p>
          <div v-if="importPreview?.reactions?.length" class="import-review-list">
            <fieldset v-for="(reaction, index) in importPreview.reactions" :key="`${reaction.scheme_number}-${index}`" class="import-review-card" :disabled="importConfirmLoading">
              <div class="import-card-title"><strong><template v-if="documentType === 'scifinder'">Scheme {{ reaction.scheme_number }} · </template>反应 {{ index + 1 }}</strong><span>PDF 第 {{ reaction.page }} 页</span><em v-if="incomplete(reaction)">待补全</em></div>
              <div v-if="reaction.paper_evidence?.length" class="import-notice">
                <p v-for="(line, i) in pdfEvidenceLines(reaction)" :key="i">{{ line }}</p>
              </div>
              <label class="field"><span>标题</span><input v-model="reaction.title" placeholder="未提取到标题" /></label>
              <div class="import-edit-grid">
                <label class="field"><span>反应物（用分号分隔）</span><textarea v-model="reaction.reactants_text" rows="2" placeholder="反应物名称" /></label>
                <label class="field"><span>产物（用分号分隔）</span><textarea v-model="reaction.products_text" rows="2" placeholder="产物名称" /></label>
              </div>
              <div class="import-edit-grid import-edit-meta">
                <label class="field"><span>收率</span><input v-model="reaction.yield_text" placeholder="例如 85%" /></label>
                <label class="field"><span>温度</span><input v-model="reaction.temperature_text" placeholder="例如 80 °C" /></label>
                <label class="field"><span>时间</span><input v-model="reaction.time_text" placeholder="例如 3 h" /></label>
              </div>
              <details class="resource-fields">
                <summary>核对设备与物料</summary>
                <p>同类项目用分号分隔。原文未说明请留空，只有明确不需要时才填“无”。</p>
                <div class="import-edit-grid">
                  <label class="field" v-for="(label, key) in {equipment:'设备', reagents:'试剂', solvents:'溶剂', catalysts:'催化剂'}" :key="key">
                    <span>{{ label }}</span><input v-model="reaction.resourceFields[key]" placeholder="未记录" />
                  </label>
                </div>
              </details>
              <label class="field"><span>文献来源</span><textarea v-model="reaction.source_text" rows="2" placeholder="期刊、年份、DOI 或专利" /></label>
            </fieldset>
          </div>
          <button v-if="importPreview?.reactions?.length" class="confirm-import-button" type="button" :disabled="importConfirmLoading || incompleteImportCount > 0" @click="confirmImport">
            {{ importConfirmLoading ? '正在写入数据库…' : '确认校对并导入数据库' }}
          </button>
          <p v-if="importError" class="import-error">{{ importError }}</p>
          <div v-if="importMessage" ref="importResult" class="import-result">
            <p role="status" class="import-success">{{ importMessage }}</p>
            <button v-if="splicing" class="import-button" @click="importOpen = false">{{ labMode ? '返回自动匹配' : '返回论文选择' }}</button>
            <template v-else-if="importedProducts.length">
              <label class="field"><span>本次导入的产物</span>
                <select v-model="chosenProduct">
                  <option v-for="name in importedProducts" :key="name" :value="name">{{ name }}</option>
                </select>
              </label>
              <button class="import-button" :disabled="busy" @click="applyImportedProduct">填入目标产物</button>
            </template>
          </div>
      </section>

      <section v-if="!splicing && !editorOpen && !importOpen && !busy && (multi ? !paths && !pathError : !result)" class="starter">
        <div class="starter-text">
          <h2>{{ multi ? '从中间产物找到连续路线' : '从一条反应开始' }}</h2>
          <p v-if="multi">按完整物质名串联 2 至 5 段反应。只填目标产物，可反查可能的起点。</p>
          <p v-else>{{ exactProduct ? '输入目标产物，按完整名称、结构或登记号查找反应。也可以先导入 PDF，校对后再比较路线。' : '按关键词查找相关反应，包括原料和衍生物。' }}</p>
          <button class="action" :disabled="busy" @click="analyzeExample">
            <UiIcon :name="multi ? 'route' : 'flask'" />{{ multi ? '查看模拟路线' : '分析演示反应' }}
          </button>
        </div>
        <div class="sample-map">
          <ReactionMap :compounds="multi ? ['苯甲醇','苯甲醛','肉桂酸'] : ['苯甲醛','肉桂酸']" />
          <small>{{ multi ? '多步模拟案例' : '演示反应' }}</small>
        </div>
      </section>
      <div v-show="multi" ref="pathPanel" class="path-results">
        <p v-if="pathLoading" role="status" class="analysis-summary">正在连接中间产物并核对各段条件…</p>
        <p v-else-if="pathError" role="alert" class="error-toast">{{ pathError }}</p>
        <MultiStepResults v-else-if="paths" :result="paths" :outdated="pathOutdated"
          @select="spliceIndex = $event" @direct="openDirect" @example="fillExample" @library="setDataset('library')" />
      </div>
      <div v-show="!multi">
      <p v-if="loading" role="status" class="analysis-summary">正在检索反应、核对实验室条件并整理分析结果…</p>
      <div v-if="result && !error && !loading" ref="resultPanel" class="analysis-summary">
        <strong>{{ result.starting_material ? result.starting_material + ' → ' : '' }}{{ result.query }}</strong>
        <span>{{ result.exact_product ? '精确产物' : '相关反应' }} · {{ reactions.length }} 条记录</span>
        <span v-if="result.filter_matches">{{ appliedFilters }}</span>
        <span v-if="result.truncated">仅分析前 30 条，请缩小检索范围。</span>
        <p v-if="outdated" class="stale" role="status">输入已修改，下方仍是上次结果。请重新分析后再生成草案。</p>
      </div>
      <!-- Results -->
      <div v-if="result && !error && !loading" class="results-area">
        <nav v-if="rankedReactions.length" class="result-left" aria-label="候选路线导航">
          <h3>候选路线</h3>
          <div class="route-index">
            <button v-for="(reaction, index) in rankedReactions" :key="reaction.id"
              type="button" :aria-current="activeRoute === index ? 'true' : undefined"
              :aria-controls="'reaction-' + reaction.id" @click="focusRoute(index)">
              <span class="route-id">反应 #{{ reaction.id }}
                <span v-if="reaction.checks?.length" :class="decision(reaction).status">{{ decision(reaction).label }}</span>
              </span>
              <span class="route-name">{{ reaction.reactants_text || reaction.reactant_smiles || '原料待核对' }} → {{ reaction.products_text || reaction.product_smiles || '产物待核对' }}</span>
              <span class="route-values">{{ reaction.yield_ || '收率未记录' }} · {{ reaction.conditions_summary?.map(c => c.temperature).filter(Boolean).join(' / ') || '温度未记录' }}</span>
            </button>
          </div>
        </nav>

        <!-- Route Cards -->
        <div class="result-right">
          <h3>路线评分</h3>
          <div v-if="result.filter_matches" class="filter-summary">
            <strong>满足全部筛选 {{ result.filter_matches.total_exact }} / {{ result.filter_matches.total_ranked }} 条</strong>
            <span>展示 {{ result.filter_matches.items?.length || 0 }} 条；先按已证实满足的条件数排序；数量相同时比较综合评分。冲突和证据不足均不计为满足。</span>
          </div>
          <div class="route-cards">
            <RouteComparison v-if="rankedReactions.length >= 2"
              :reactions="rankedReactions" :score-for="scoreFor" :generating="planLoading" :disabled="outdated"
              @generate="createPlan" />
            <div v-if="experimentPlan" ref="draftPanel" class="draft-panel">
              <PlanDraft :draft="experimentPlan" :context="planContext" @dirty="editedDraft = $event" />
            </div>
            <ReactionCard
              v-for="(reaction, idx) in rankedReactions"
              :key="reaction.id"
              :id="'reaction-' + reaction.id" tabindex="-1"
              :reaction="reaction"
              :score="scoreFor(reaction.id)"
              :rank="idx + 1"
              :selected="activeRoute === idx"
              :show-generate-btn="true"
              :generating="planLoading" :disabled="outdated"
              @select="activeRoute = idx"
              @generate="createPlan"
            />
            <p v-if="!rankedReactions.length" class="no-routes">未找到符合当前原料和目标的记录。{{ result.exact_product ? '请核对完整产物名，或取消“精确匹配产物”查找相关反应。' : '请尝试其他关键词。' }}</p>
          </div>

          <section v-if="result.literature?.sources?.length" class="literature-panel">
            <h3>相关文献</h3>
            <article v-for="(paper, index) in result.literature.sources" :key="`${paper.title}-${index}`" class="paper-row">
              <strong>{{ paper.title || '未提供标题' }}</strong>
              <span>{{ [paper.authors, paper.journal, paper.year].filter(Boolean).join(' · ') || '文献信息不完整' }}</span>
              <a v-if="paper.doi" :href="`https://doi.org/${paper.doi}`" target="_blank" rel="noopener noreferrer">DOI: {{ paper.doi }}</a>
            </article>
          </section>

          <!-- LLM Analysis Report -->
          <div v-if="result.answer" class="answer-panel">
            <h3>{{ result.report_mode === 'ai' ? 'AI 分析报告' : '分析说明' }}</h3>
            <AnalysisReport :text="result.answer" />
          </div>
        </div>
      </div>

      <!-- Error -->
      <div v-if="error" ref="resultPanel" role="alert" class="error-toast">{{ error }}</div>

      </div>

      <!-- Data source hint -->
      <div v-if="!multi && result && !error" class="data-hint">
        收率、温度与时间来自已收录的反应记录。请结合原文复核缺失或冲突的条件。
      </div>


    </div>
  </MainLayout>
</template>

<style scoped>
.resource-fields summary { cursor:pointer; font-size:13px; color:var(--primary) }
.resource-fields p { font-size:12px; color:var(--text-light); margin:6px 0 }
.splice-mode { display:inline-flex; background:#f0f3fa; border-radius:9px; padding:4px; gap:4px; margin-bottom:17px; max-width:100% }
.splice-mode button { color:var(--text-light); font-size:13px; font-weight:600; padding:7px 13px; border-radius:6px; cursor:pointer; background:none; border:0 }
.splice-mode button[aria-pressed=true] { background:white; box-shadow:0 1px 4px #1939721a; color:var(--primary) }
@media (max-width:440px) { .splice-mode button { padding:6px; font-size:12px } }
.planner-title,.planner-head,.tools,.planner-mode,.demo-row,.demo-row span,.options summary,.matching { display:flex; align-items:center; gap:9px }
.planner-title,.planner-head { justify-content:space-between; flex-wrap:wrap }
.planner-title h1 { margin-right:8px }
.planner-head { border-bottom:1px solid var(--border); margin-bottom:18px }
.input-panel,.scifinder-import,.starter { background:white; border:1px solid var(--border); border-radius:14px; padding:0 24px 17px; box-shadow:var(--shadow); margin-bottom:24px }
.planner-mode { gap:25px }
.planner-mode button,.demo-row button,.clear-limits,.close-tool { border:none; background:none; color:var(--primary); cursor:pointer; font-size:13px; font-weight:550 }
.planner-mode button { color:var(--text-light); padding:16px 3px 14px; border-bottom:3px solid transparent; margin-bottom:-1px; font-size:15px }
.planner-mode button[aria-pressed=true] { color:var(--primary); border-color:currentColor; font-weight:650 }
.demo-row { gap:14px }
.demo-row span { gap:6px; color:var(--text-light); font-size:13px }
.demo-row .sim { color:#704aa8 }
.demo-row button { border-left:1px solid var(--border); padding-left:14px }
.demo-row button:hover,.clear-limits:hover { text-decoration:underline }
.ip-search { display:grid; grid-template-columns:minmax(0,1fr) 21px minmax(0,1fr) minmax(145px,auto); gap:15px; align-items:end }
.ip-search.chained { grid-template-columns:minmax(0,1fr) 21px minmax(0,1fr) minmax(105px,12%) auto }
.direction { margin-bottom:11px; color:#7789a5 }
.field { display:grid; gap:7px; font-size:13px; color:#3e506c; min-width:0; font-weight:550 }
.field input,.field select { width:100%; height:43px; padding:8px 12px; border:1px solid #cfd9e8; border-radius:8px; background:white; font-size:15px; color:var(--text); font-weight:500 }
.field input::placeholder { color:#77859b; font-size:14px; font-weight:400 }
.field select { cursor:pointer }
.field input:focus,.field select:focus { border-color:var(--primary) }
.search-btn { min-height:43px; padding-inline:22px }
.options { margin-top:16px }
.matching { float:right; font-size:13px; cursor:pointer; line-height:26px }
.matching input { width:15px; height:15px }
.constraint-panel { color:var(--text); font-size:13px }
.options summary { width:fit-content; flex-wrap:wrap; gap:7px; cursor:pointer; list-style:none; color:#435674; font-weight:550; min-height:26px }
.options summary::-webkit-details-marker { display:none }
.options details[open] summary svg:nth-child(2) { transform:rotate(180deg) }
.options summary:hover { color:var(--primary) }
.current-limits { padding:3px 10px; background:#edf2ff; color:#2c4fbe; margin-left:4px; border-radius:6px; font-size:12px; overflow-wrap:anywhere }
.clear-limits { margin-top:14px }
.structure-panel { margin:15px 0 0; padding-top:15px; border-top:1px solid var(--border); font-size:13px; clear:both }
.structure-intro { margin:6px 0 12px; color:var(--text-light) }
.starter { display:grid; grid-template-columns:minmax(210px, .8fr) minmax(0,1.3fr); gap:4%; align-items:center; padding:28px }
.starter-text h2 { font-size:20px; font-weight:650 }
.starter-text p { margin:9px 0 19px; color:var(--text-light); line-height:1.8 }
.sample-map { padding:20px 5% 12px; color:#223e68; border-radius:10px; text-align:center; background:#f6f9ff radial-gradient(#d9e3f6 .85px,transparent 1px) 0 0 / 16px 16px }
.sample-map small { margin-top:10px; display:block; color:var(--text-light) }
.path-results,.scifinder-import { scroll-margin-top:20px }
.constraint-grid { clear:both; display: grid; grid-template-columns: repeat(3, minmax(120px, 1fr)); gap: 12px; margin-top: 14px; }
.constraint-note { color: var(--text-light); font-size: 12px; margin: 9px 0 0; }
.scifinder-import { padding:20px 24px; }
.import-heading { display:flex; justify-content:space-between; gap:15px; align-items:baseline }
.close-tool { padding:4px; color:var(--text-light) }
.import-heading h3 { margin: 0 0 4px; color: var(--text); font-size: 14px; }
.import-heading p, .import-summary { margin: 0 0 12px; color: var(--text-light); font-size: 12px; }
.import-controls { display: grid; grid-template-columns: minmax(120px,.65fr) minmax(175px,1.4fr) minmax(100px,.6fr) auto; gap: 12px; align-items: end; }
.import-file input { padding: 8px 0; border: 0; font-size: 12px; }
.scheme-limit input { width: 100%; box-sizing: border-box; padding: 9px 10px; border: 1px solid var(--border); border-radius: var(--radius); }
.import-button, .confirm-import-button { padding: 10px 16px; background: var(--primary); color: #fff; border: 0; border-radius: var(--radius); font-weight: 600; cursor: pointer; }
.import-button:disabled, .confirm-import-button:disabled { opacity: .55; cursor: not-allowed; }
.import-notice { padding: 10px 12px; color: #854d0e; background: #fffbeb; border-radius: 8px; font-size: 12px; }
.import-review-list { display: flex; flex-direction: column; gap: 10px; max-height: 600px; overflow: auto; padding: 2px; }
.import-review-card { min-width:0; display: flex; flex-direction: column; gap: 10px; padding: 14px; border: 1px solid var(--border); border-radius: var(--radius); background: var(--card); }
.import-card-title { display: flex; justify-content: space-between; gap: 12px; color: var(--text); font-size: 12px; }
.import-card-title span { color: var(--text-light); }
.import-card-title em { color: #b45309; font-size: 11px; font-style: normal; font-weight: 700; }
.import-edit-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
.import-edit-meta { grid-template-columns: repeat(3, minmax(0, 1fr)); }
.import-review-card textarea { width: 100%; box-sizing: border-box; resize: vertical; padding: 9px 10px; border: 1px solid var(--border); border-radius: var(--radius); font: inherit; font-size: 13px; }
.import-error, .import-success { margin: 10px 0 0; font-size: 12px; }
.import-error { color: #991b1b; }
.import-success { color: #166534; }
.confirm-import-button { margin-top:12px; }


.analysis-summary, .import-result { display:flex; gap:10px 16px; align-items:center; flex-wrap:wrap; font-size:13px; color:var(--text-light); overflow-wrap:anywhere }
.analysis-summary { margin:0 0 20px; padding:14px 18px; border:1px solid var(--border); border-radius:var(--radius); background:var(--card) }
.analysis-summary strong { font-size:16px; color:var(--primary) }
.analysis-summary, .draft-panel { scroll-margin-top:20px }
.stale { width:100%; color:var(--warning); font-weight:600 }
.import-result { margin-top:14px; align-items:end }
.import-result .field { flex:1; min-width:min(220px,100%) }
.import-success { align-self:center; font-size:13px }
.field, .ip-search { min-width:0 }

/* Results */
.results-area { display: flex; gap: 20px; }
.result-left { width: 260px; flex-shrink: 0; }
.result-right { flex: 1; min-width: 0; }
.results-area h3 { font-size: 14px; font-weight: 600; margin-bottom: 12px; color: var(--text); }

.result-left { position:sticky; top:18px; align-self:flex-start; max-height:calc(100vh - 36px); overflow:auto }
.route-index { display:grid; gap:8px }
.route-index button { display:grid; gap:5px; text-align:left; padding:12px; border:1px solid var(--border); border-radius:var(--radius); color:var(--text); background:var(--card); cursor:pointer; overflow-wrap:anywhere }
.route-index button:hover, .route-index button[aria-current] { border-color:var(--primary); background:var(--primary-pale) }
.route-id { display:flex; justify-content:space-between; font-weight:650; font-size:13px }
.route-id .met { color:var(--primary) }
.route-id .conflict { color:var(--danger) }
.route-id .unknown { color:#8b5409 }
.route-name, .route-values { font-size:12px; line-height:1.5 }
.route-values { color:var(--text-light); font-variant-numeric:tabular-nums }
.rc-card { scroll-margin-top:20px; overflow-wrap:anywhere }

/* Route Cards (样式已迁移至 ReactionCard 组件) */
.route-cards { display: flex; flex-direction: column; gap: 10px; }
.filter-summary { display: flex; flex-direction: column; gap: 4px; margin: -2px 0 12px; padding: 11px 13px; border: 1px solid #B7D8D0; border-radius: 9px; background: #F1FAF7; color: #285E53; font-size: 12px; }
.filter-summary strong { font-size: 13px; }
.filter-summary span { color: #597D75; }
.no-routes { padding: 18px; border: 1px dashed var(--border); border-radius: var(--radius); color: var(--text-light); font-size: 13px; }
.literature-panel { margin-top: 18px; padding: 18px; border: 1px solid var(--border); border-radius: var(--radius); background: var(--card); }
.literature-panel h3 { margin: 0 0 12px; }
.paper-row { display: flex; flex-direction: column; gap: 4px; padding: 10px 0; border-top: 1px solid var(--border); font-size: 12px; }
.paper-row strong { font-size: 13px; color: var(--text); }
.paper-row span { color: var(--text-light); }
.paper-row a { color: var(--primary); text-decoration: none; }

/* Answer panel */
.answer-panel { margin-top: 24px; background: var(--card); border: 1px solid var(--border); border-radius: var(--radius); padding: 20px; }
.answer-panel h3 { font-size: 15px; font-weight: 600; color: var(--primary); margin-bottom: 12px; }


.error-toast { max-width: 500px; margin: 24px auto; padding: 16px 24px; background: #fef2f2; color: #991b1b; border-radius: 12px; text-align: center; }


/* Data hint */
.data-hint { margin-top: 16px; padding: 10px 16px; background: var(--card); border: 1px dashed var(--border); border-radius: var(--radius); font-size: 12px; color: var(--text-light); }
.data-hint code { font-family: var(--mono); background: #F3F4F6; padding: 1px 6px; border-radius: 4px; }

@media (max-width: 960px) {
  .ip-search,.ip-search.chained { gap:10px }
  .search-btn { padding-inline:14px }
  .result-left { width:215px }
  .import-controls { grid-template-columns:repeat(2,minmax(0,1fr)) }
}
@media (max-width: 768px) {
  .planner-mode button { padding:7px 12px }
  .input-panel { padding:0 16px 15px }
  .ip-search,.ip-search.chained { grid-template-columns:minmax(0,1fr) 19px minmax(0,1fr); align-items:end }
  .depth { grid-column:1 }
  .search-btn { grid-column:1/-1 }
  .chained .search-btn { grid-column:2/-1 }
  .planner-mode { gap:10px }
  .planner-mode button { padding:13px 3px }
  .demo-row { gap:9px }
  .demo-row button { padding-left:9px }
  .constraint-grid,.import-edit-grid,.import-edit-meta { grid-template-columns:repeat(2,minmax(0,1fr)) }
  .starter { grid-template-columns:1fr; gap:18px; padding:19px }
  .starter-text p { font-size:13px }
  .scifinder-import { padding:16px }
  .sample-map { padding-inline:10px }
  .results-area { flex-direction: column; }
  .result-left { position:static; width:100%; max-height:none }
  .route-index { display:flex; overflow-x:auto; padding:3px }
  .route-index button { flex:0 0 210px }
  .result-right { width:100% }
}
@media(max-width:560px){
  .planner-head { gap:12px; padding-bottom:11px; margin-bottom:13px }
  .planner-mode { width:100%; border-bottom:1px solid var(--border); gap:21px }
  .demo-row { width:100%; justify-content:space-between }
  .demo-row button { border-left:0; padding:4px 0 }
  .planner-title { gap:11px }
  .tools .action { padding:7px 10px; min-height:35px }
  .import-controls,.import-edit-grid,.ip-search:not(.chained) { grid-template-columns:1fr }
  .ip-search:not(.chained) .direction { display:none }
  .ip-search.chained { grid-template-columns:1fr 1.4fr; gap:12px }
  .ip-search.chained .direction { display:none }
  .chained .field:not(.depth) { grid-column:1/-1 }
  .matching { float:none; margin-bottom:6px }
  .current-limits { max-width:100%; margin-left:0 }
}
@media(max-width:440px){
  .planner-mode { gap:4px; justify-content:space-between }
  .planner-mode button { font-size:14px; padding-inline:0 }
}
@media(max-width:375px){.constraint-grid,.ip-search.chained { grid-template-columns:1fr }.chained .search-btn { grid-column:1 }}

</style>
