<script setup>
import { computed, onMounted, onBeforeUnmount, ref } from 'vue'
import { onBeforeRouteLeave, useRouter } from 'vue-router'
import { getLaboratory, saveLaboratory, labCategories } from '../api/chemistry.js'
import MainLayout from '../layouts/MainLayout.vue'
import UiIcon from '../components/UiIcon.vue'

const router = useRouter()
const profile = ref(null)
const snapshot = ref('')
const saving = ref(false)
const error = ref('')
const active = ref('equipment')
const kinds = Object.keys(labCategories)
const units = ['g','mg','kg','mL','L','mol','mmol','瓶','份']
const ready = item => item.enabled && item.quantity > 0
const rows = kind => profile.value.items.filter(i => i.kind === kind)
const available = kind => rows(kind).filter(ready).length
const dirty = computed(() => profile.value && snapshot.value !== JSON.stringify(profile.value))
const validLimit = v => v !== '' && v != null
const validation = computed(() => {
  const p = profile.value
  if (!p) return ''
  if (!p.name.trim()) return '请填写实验室名称。'
  if (validLimit(p.max_time_hours) && p.max_time_hours <= 0) return '最长单段时间必须大于零。'
  if (validLimit(p.min_temperature) && validLimit(p.max_temperature) && p.min_temperature > p.max_temperature) return '最低温度不能高于最高温度。'
  const seen = new Set()
  for (const i of p.items) {
    const name = i.name.trim()
    if (!name || /[;；、]/.test(name) || /^(无|不使用|none|未记录|未知|unknown)$/i.test(name)) return '请在「' + labCategories[i.kind] + '」中逐行填写完整名称。'
    if (seen.has(i.kind + ':' + name)) return '同一类别不能重复登记「' + name + '」。'
    seen.add(i.kind + ':' + name)
    if (!validLimit(i.quantity) || i.quantity < 0 || i.quantity > 1e12 || (i.kind === 'equipment' && !Number.isInteger(i.quantity))) return '请核对「' + name + '」的数量。'
  }
  return ''
})
const usable = computed(() => {
  const p = profile.value
  return p && (p.enforce.length || [p.min_temperature,p.max_temperature,p.max_time_hours].some(validLimit))
})
function accept(data) {
  profile.value = data
  snapshot.value = JSON.stringify(data)
}
async function load() {
  error.value = ''
  try {
    accept(await getLaboratory() || { revision:0, name:'我的实验室', min_temperature:null,
      max_temperature:null, max_time_hours:null, items:[], enforce:[] })
  } catch { error.value = '无法读取档案，请刷新或重新登录。' }
}
function add() {
  const p = profile.value
  if (!rows(active.value).length && !p.enforce.includes(active.value)) p.enforce.push(active.value)
  const device = active.value === 'equipment'
  p.items.push({ kind:active.value, name:'', quantity:device ? 1 : 0, unit:device ? '台' : 'g', enabled:true })
}
function remove(item) {
  profile.value.items = profile.value.items.filter(i => i !== item)
}
async function save(go) {
  if (validation.value || saving.value) return
  saving.value = true
  error.value = ''
  try {
    const body = { ...profile.value }
    for (const key of ['min_temperature','max_temperature','max_time_hours']) if (body[key] === '') body[key] = null
    if (dirty.value || !body.revision) accept(await saveLaboratory(body))
    saving.value = false
    if (go) await router.push('/route-planning?mode=lab')
  } catch (e) {
    error.value = e.response?.data?.message || '保存失败，请检查网络后重试。'
  } finally { saving.value = false }
}
function unload(e) {
  if (dirty.value) { e.preventDefault(); e.returnValue = '' }
}
onMounted(() => { load(); window.addEventListener('beforeunload', unload) })
onBeforeUnmount(() => window.removeEventListener('beforeunload', unload))
onBeforeRouteLeave(() => !saving.value && (!dirty.value || window.confirm('实验室档案尚未保存，确定放弃修改吗？')))
</script>

<template>
  <MainLayout>
    <header class="page-intro">
      <h1>实验室管理</h1>
      <p>管理当前账号的实验室档案。自动拼接会读取已保存的条件，只核对你启用的类别。</p>
    </header>
    <p v-if="error" class="alert" role="alert">{{ error }}</p>
    <p v-if="!profile && !error">正在读取实验室档案…</p>
    <form v-if="profile" @submit.prevent="save($event.submitter?.value === 'plan')">
      <fieldset :disabled="saving">
        <section>
          <div class="row">
            <h2><UiIcon name="filter" />环境与时间</h2>
            <span class="state" role="status">{{ dirty ? '有未保存的修改' : profile.revision ? '已保存 · 版本 ' + profile.revision : '首次设置' }}</span>
          </div>
          <div class="fields">
            <label>实验室名称<input v-model="profile.name" maxlength="60" required /></label>
            <label>最低温度 (°C)<input v-model.number="profile.min_temperature" type="number" min="-100" max="1000" step="any" placeholder="不限" /></label>
            <label>最高温度 (°C)<input v-model.number="profile.max_temperature" type="number" min="-100" max="1000" step="any" placeholder="不限" /></label>
            <label>最长单段时间 (小时)<input v-model.number="profile.max_time_hours" type="number" min="0.001" max="1000" step="any" placeholder="不限" /></label>
          </div>
        </section>
        <section>
          <div class="row">
            <h2><UiIcon name="layers" />设备与库存</h2>
            <span>可用 / 登记</span>
          </div>
          <div class="categories">
            <button type="button" v-for="key in kinds" :key="key" :aria-label="labCategories[key]" :aria-pressed="active === key" @click="active = key">
              <span>{{ labCategories[key] }}</span><b>{{ available(key) }} <small>/ {{ rows(key).length }}</small></b>
              <span class="mark" :class="{ on: profile.enforce.includes(key) }">{{ profile.enforce.includes(key) ? '参与核对' : '不限制' }}</span>
            </button>
          </div>
          <div class="row tools">
            <label class="check"><input type="checkbox" v-model="profile.enforce" :value="active" />核对{{ labCategories[active] }}清单</label>
            <button class="action" type="button" :disabled="profile.items.length >= 300" @click="add">＋ 添加{{ labCategories[active] }}</button>
          </div>
          <div v-if="!rows(active).length" class="empty">
            <UiIcon :name="active === 'equipment' ? 'layers' : 'flask'" :size="26" />
            <strong>尚未登记{{ labCategories[active] }}</strong>
            <span>首次添加会启用这一类的核对。可取消勾选，仅保留台账。</span>
          </div>
          <div class="item" v-for="(item,i) in rows(active)" :key="active + i">
            <input :aria-label="labCategories[active] + '名称 ' + (i+1)" v-model="item.name" maxlength="120" required placeholder="完整名称，与反应记录一致" />
            <div class="amount">
              <input :aria-label="'数量 ' + (i+1)" type="number" min="0" max="1000000000000" :step="active === 'equipment' ? 1 : 'any'" v-model.number="item.quantity" required />
              <select :aria-label="'单位 ' + (i+1)" v-model="item.unit">
                <option v-for="unit in active === 'equipment' ? ['台'] : units" :key="unit">{{ unit }}</option>
              </select>
            </div>
            <label class="check"><input type="checkbox" v-model="item.enabled" :aria-label="'启用 ' + (i+1)" />{{ ready(item) ? '可用' : item.enabled ? '已用尽' : '停用' }}</label>
            <button type="button" class="remove" :aria-label="'移除 ' + (i+1)" @click="remove(item)">移除</button>
          </div>
          <p class="warn" v-if="profile.enforce.includes(active) && !available(active)">此类可用清单为空。启用核对后，需要该类资源或记录不明的路线不会通过。</p>
          <p class="note">按完整名称匹配。停用或数量为 0 的项目不计为可用。系统不计算用量是否充足，也不会自动扣减库存。</p>
        </section>
        <footer>
          <p :class="{ warn: validation }" role="status">{{ validation || (usable ? '保存后可直接按档案匹配路线。' : '填写环境限制或启用一类核对，即可用于自动拼接。') }}</p>
          <button class="action" type="submit" :disabled="!!validation">保存档案</button>
          <button class="action primary" type="submit" value="plan" :disabled="!!validation || !usable">保存并规划路线 <UiIcon name="arrow" :size="16" /></button>
        </footer>
      </fieldset>
    </form>
  </MainLayout>
</template>

<style scoped>
fieldset { min-width:0; border:0; display:grid; gap:20px }
section { background:white; border:1px solid var(--border); box-shadow:var(--shadow); padding:22px; min-width:0; border-radius:14px }
.row,h2,.check,.amount,footer { display:flex; align-items:center; gap:10px }
.row { justify-content:space-between; flex-wrap:wrap }
h2 { font-size:17px; font-weight:650 }
h2 svg { color:var(--primary) }
.row span,.note,footer p,.empty span { font-size:13px; color:var(--text-light) }
.fields,.categories,.item { display:grid; align-items:center; gap:12px }
.fields { grid-template-columns:1.6fr repeat(3,minmax(0,1fr)); margin-top:17px }
label { display:grid; gap:6px; font-size:13px; font-weight:550; color:#405474; min-width:0 }
input:not([type=checkbox]),select { min-width:0; width:100%; height:40px; padding:7px 10px; border:1px solid #cfd9e8; border-radius:8px; background:white; font-size:14px; color:var(--text) }
button,.check { cursor:pointer }
.categories { grid-template-columns:repeat(5,minmax(0,1fr)); margin:18px 0 22px }
.categories button { min-width:0; display:flex; flex-direction:column; align-items:start; gap:5px; text-align:left; padding:13px 16px; background:#f7f9fd; border:1px solid transparent; border-radius:10px; font-size:14px; font-weight:600 }
.categories button[aria-pressed=true] { border-color:var(--primary); color:var(--primary); background:#eff3ff }
.categories b { font-size:21px }
.categories small { font-size:14px; color:var(--text-light); font-weight:500 }
.mark { font-size:12px; color:var(--text-light); font-weight:500 }
.on { color:var(--success) }
.tools { margin-bottom:12px }
.tools button { min-height:35px; font-size:13px }
.item { grid-template-columns:minmax(0,1fr) minmax(156px,26%) 80px 50px; padding:10px 0; border-top:1px solid var(--border) }
.amount select { flex:none; width:76px }
.remove { background:none; border:none; color:var(--danger); padding:7px 2px }
.note,.warn,.alert { margin-top:13px; font-size:13px }
.warn,.alert { color:var(--warning) }
.alert { margin-bottom:15px }
.empty { display:grid; justify-items:center; gap:7px; padding:26px 12px; text-align:center; border-radius:9px; border:1px dashed #ced8ee; background:#fbfcff }
.empty svg { color:var(--primary) }
footer { flex-wrap:wrap }
footer p { flex:1; margin-right:auto; min-width:180px }
@media(max-width:980px){.fields { grid-template-columns:1fr 1fr }.categories { gap:7px }.categories button { padding:10px } }
@media(max-width:680px){
  section { padding:14px }
  .item { grid-template-columns:1fr auto }.item>input,.amount { grid-column:1/-1 }
  .categories { grid-template-columns:repeat(3,minmax(0,1fr)) }
  footer p { flex-basis:100% }
  footer button { flex-grow:1; padding-inline:9px }
}
@media(max-width:420px){ .fields { grid-template-columns:1fr }.categories button { font-size:13px; padding:8px 6px }.categories b { font-size:17px } }
</style>
