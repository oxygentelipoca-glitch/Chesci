<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { getLaboratory, labCategories } from '../api/chemistry.js'
import UiIcon from './UiIcon.vue'

const props = defineProps({
  dataset: String, busy: Boolean, initialStart: String, initialTarget: String,
})
const emit = defineEmits(['submit', 'ready', 'import'])
const model = defineModel()
const demo = props.dataset === 'example'
const profile = ref(null)
const using = ref(false)
const pending = ref(!demo)
const profileError = ref(false)
const summary = computed(() => {
  const p = profile.value
  if (!p) return []
  const values = []
  if (p.min_temperature != null) values.push('最低 ' + p.min_temperature + ' °C')
  if (p.max_temperature != null) values.push('最高 ' + p.max_temperature + ' °C')
  if (p.max_time_hours != null) values.push('单段 ≤ ' + p.max_time_hours + ' h')
  for (const kind of p.enforce) {
    const count = p.items.filter(i => i.kind === kind && i.enabled && i.quantity > 0).length
    values.push(labCategories[kind] + ' ' + count + ' 项可用')
  }
  return values
})
const start = ref(demo ? '原料甲' : props.initialStart || '')
const target = ref(demo ? '产物乙' : props.initialTarget || '')
const hops = ref(5)
const low = ref('')
const high = ref(demo ? 60 : '')
const duration = ref('')
const yieldLimit = ref('')
const solvents = ref('')
const catalysts = ref('')
const noCatalyst = ref(false)
const noSolvent = ref(false)

function inventory(text) {
  const items = [...new Set(text.split(/[;；、\n]/).map(s => s.trim()).filter(Boolean))]
  return items.length ? items : undefined
}
const form = computed(() => using.value ? {
  starting_material: start.value.trim() || undefined, query: target.value.trim(), max_hops: hops.value,
  profile_revision: profile.value.revision, min_yield: yieldLimit.value === '' ? undefined : yieldLimit.value,
} : ({
  starting_material: start.value.trim() || undefined, query: target.value.trim(), max_hops: hops.value,
  max_temperature: high.value === '' ? undefined : high.value,
  max_time_hours: duration.value === '' ? undefined : duration.value,
  min_yield: yieldLimit.value === '' ? undefined : yieldLimit.value,
  catalyst: noCatalyst.value ? 'without' : undefined,
  solvent: noSolvent.value ? 'without' : undefined,
  lab: {
    min_temperature: low.value === '' ? undefined : low.value,
    allowed_solvents: noSolvent.value ? undefined : inventory(solvents.value),
    allowed_catalysts: noCatalyst.value ? undefined : inventory(catalysts.value),
  },
}))
const warning = computed(() => {
  if (pending.value) return '正在读取实验室档案…'
  if (using.value) return target.value.trim() && target.value.trim() === start.value.trim() ? '起点和目标不能相同。' : ''
  if ((!noSolvent.value && solvents.value.trim() && !form.value.lab.allowed_solvents) ||
      (!noCatalyst.value && catalysts.value.trim() && !form.value.lab.allowed_catalysts)) return '请填写有效物料名称。'
  if (low.value !== '' && high.value !== '' && low.value > high.value) return '最低温度不能高于最高温度。'
  if (form.value.query && form.value.query === form.value.starting_material) return '起点和目标不能相同。'
  if ([high.value, low.value, duration.value].every(v => v === '') && !noSolvent.value && !noCatalyst.value &&
      !form.value.lab.allowed_solvents && !form.value.lab.allowed_catalysts) return '至少填写一项温度、时间或物料限制。'
  return ''
})
watch(form, value => { model.value = value }, { immediate: true })
onMounted(async () => {
  if (demo) return emit('ready')
  try {
    profile.value = await getLaboratory()
    using.value = summary.value.length > 0
  } catch {
    profileError.value = true
  } finally { pending.value = false }
})
function reset() {
  low.value = high.value = duration.value = yieldLimit.value = solvents.value = catalysts.value = ''
  noSolvent.value = noCatalyst.value = false
}
</script>

<template>
  <form class="lab" @submit.prevent="!warning && target.trim() && emit('submit')">
    <div class="goal">
      <label>起始原料<input v-model="start" maxlength="200" placeholder="可选，留空找所有起点" /></label>
      <UiIcon name="arrow" />
      <label>目标产物<input v-model="target" maxlength="500" placeholder="请输入完整产物名" required /></label>
      <label>总段数上限<select v-model.number="hops"><option v-for="n in [2,3,4,5]" :key="n" :value="n">{{ n }} 段</option></select></label>
    </div>
    <div class="bar">
      <strong><UiIcon name="filter" :size="16" />实验室条件</strong>
      <RouterLink v-if="!demo" to="/laboratory">{{ profile ? '管理实验室档案' : '设置我的实验室' }}</RouterLink>
      <button v-if="!using" type="button" @click="reset">清空条件</button>
    </div>
    <p v-if="profileError" class="warning">档案读取失败。当前仅使用手填条件，请刷新或重新登录。</p>
    <div v-if="profile && summary.length" class="saved">
      <label><input type="checkbox" v-model="using" :disabled="busy" />使用已保存档案 · {{ profile.name }}（版本 {{ profile.revision }}）</label>
      <div v-if="using" class="badges"><span v-for="value in summary" :key="value">{{ value }}</span></div>
      <p v-else>本次只使用下方临时条件，不改动档案。</p>
    </div>
    <div v-if="using" class="yield-limit">
      <label>最低估算总收率 (%)<input v-model.number="yieldLimit" type="number" min="0" max="100" step="any" placeholder="不限" /></label>
      <p>仅核对已启用的档案项。不判断物料用量是否充足，不自动扣减库存。</p>
    </div>
    <div v-else class="limits">
      <label>最低温度 (°C)<input v-model.number="low" type="number" min="-100" max="1000" step="any" placeholder="不限" /></label>
      <label>最高温度 (°C)<input v-model.number="high" type="number" min="-100" max="1000" step="any" placeholder="不限" /></label>
      <label>最长单段时间 (小时)<input v-model.number="duration" type="number" min="0" max="1000" step="any" placeholder="不限" /></label>
      <label>最低估算总收率 (%)<input v-model.number="yieldLimit" type="number" min="0" max="100" step="any" placeholder="不限" /></label>
      <div class="stock">
        <label class="check"><input type="checkbox" v-model="noSolvent" />不使用溶剂</label>
        <label>可用溶剂<input v-model="solvents" :disabled="noSolvent" placeholder="分号分隔，如 水；乙醇" /></label>
      </div>
      <div class="stock">
        <label class="check"><input type="checkbox" v-model="noCatalyst" />不使用催化剂</label>
        <label>可用催化剂<input v-model="catalysts" :disabled="noCatalyst" placeholder="分号分隔，留空不限" /></label>
      </div>
    </div>
    <div class="foot">
      <div>
        <p v-if="warning" class="warning" role="status">{{ warning }}</p>
        <p>自动选两篇论文和衔接点，只返回符合已填限制的路线。物料按完整名称核对，缺少记录不算通过。</p>
        <p v-if="!demo">反应库需有两篇可衔接的论文。<button type="button" @click="emit('import')">导入论文 PDF</button></p>
      </div>
      <button class="action primary" type="submit" :disabled="busy || !!warning || !target.trim()">
        <UiIcon name="route" />{{ busy ? '核对中…' : '自动匹配并拼接' }}
      </button>
    </div>
  </form>
</template>

<style scoped>
.lab { color:#425674; font-size:13px; margin-bottom:3px }
.goal,.limits { display:grid; gap:14px; align-items:end; grid-template-columns:minmax(0,1fr) 18px minmax(0,1fr) minmax(110px,.38fr) }
.goal svg { margin-bottom:12px }
.limits { grid-template-columns:repeat(4,minmax(0,1fr)) }
label { min-width:0; display:grid; gap:6px; font-weight:550 }
input:not([type=checkbox]),select { width:100%; height:40px; border-radius:8px; padding:6px 11px; border:1px solid #cfd9e8; font-size:14px; background:#fff; color:var(--text) }
input:disabled { opacity:.55 }
.bar,.foot,.bar strong,.check { display:flex; align-items:center; gap:7px }
.foot,.bar { justify-content:space-between; gap:12px; margin:17px 0 11px }
.bar { padding-top:14px; border-top:1px solid var(--border) }
.bar strong { margin-right:auto }
.bar { flex-wrap:wrap }
.saved { padding:13px 15px; background:#f1f5ff; border-radius:10px; margin-bottom:12px }
.saved label,.badges,.yield-limit { display:flex; gap:8px; align-items:center; flex-wrap:wrap; overflow-wrap:anywhere }
.saved label { color:#2544b0; font-size:14px }
.badges { margin-top:8px }
.badges span { border:1px solid var(--border); background:white; padding:4px 8px; border-radius:6px }
.yield-limit { gap:15px; font-size:12px }
.bar strong { font-size:14px; color:var(--text) }
button:not(.action) { border:none; background:none; cursor:pointer; color:var(--primary); font-size:13px }
.stock { grid-column:span 2; min-width:0 }
.check { float:right; cursor:pointer; font-size:12px; font-weight:500 }
.stock label:not(.check) { display:block }
.stock input:not([type=checkbox]) { margin-top:6px }
.foot { color:var(--text-light); margin-bottom:0; font-size:12px }
.foot button { flex-shrink:0 }
.warning { color:var(--warning); font-weight:600 }
@media(max-width:780px){
  .limits,.goal { grid-template-columns:repeat(2,minmax(0,1fr)) }
  .goal svg { display:none }
  .goal label:last-child { grid-column:span 2 }
  .foot { flex-direction:column; align-items:stretch }
}
@media(max-width:410px){
  .goal,.limits { grid-template-columns:minmax(0,1fr) }
  .stock,.goal label:last-child { grid-column:span 1 }
}
</style>
