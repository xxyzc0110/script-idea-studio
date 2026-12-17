<template>
  <view>
    <view class="card">
      <view class="card-title">生成人物</view>
      <view class="field">
        <text class="field-label">补充要求（可选）</text>
        <textarea class="textarea" :maxlength="-1" v-model="genInstruction" placeholder="例如：需要一个反派出场，与主角有旧账" />
      </view>
      <view class="field">
        <text class="field-label">数量：{{ genCount }}</text>
        <slider :value="genCount" min="1" max="5" activeColor="#2f5d50" @change="onGenCount" />
      </view>
      <view class="row wrap gap8">
        <view class="btn primary" :class="{ disabled: generating }" @tap="generate">{{ generating ? '生成中…' : '生成人物' }}</view>
        <view class="btn plain" @tap="openNew">＋ 手动添加</view>
      </view>
    </view>

    <view v-if="!characters.length" class="empty-box mt16">还没有人物卡。可以从素材拆解得到，也可以手动添加或生成。</view>

    <view v-for="c in characters" :key="c.id" class="card">
      <view class="row-between">
        <view class="row wrap gap8">
          <text class="card-title" style="margin: 0">{{ c.name }}</text>
          <text class="chip accent">{{ c.role }}</text>
          <text v-if="c.age" class="chip">{{ c.age }}</text>
        </view>
        <view class="row gap8">
          <text class="btn sm plain" @tap="openEdit(c)">编辑</text>
          <text class="btn sm danger" @tap="remove(c)">删</text>
        </view>
      </view>
      <view v-if="c.alias" class="small muted mt8">别名：{{ c.alias }}</view>
      <view class="divider" />
      <view v-if="c.appearance" class="small kv"><text class="k">形容描述</text>{{ c.appearance }}</view>
      <view v-if="c.expression" class="small kv"><text class="k">神态</text>{{ c.expression }}</view>
      <view v-if="c.body_language" class="small kv"><text class="k">肢体</text>{{ c.body_language }}</view>
      <view v-if="c.physical" class="small kv"><text class="k">体感</text>{{ c.physical }}</view>
      <view v-if="c.psychology" class="small kv"><text class="k">心里感受</text>{{ c.psychology }}</view>
      <view v-if="arcText(c).length" class="mt8">
        <text class="chip">人物弧光</text>
        <view v-for="(a, i) in arcText(c)" :key="i" class="small mt8">{{ i + 1 }}. {{ a.stage }}：{{ a.state }}</view>
      </view>
      <view v-if="relText(c).length" class="mt8">
        <text class="chip">关系网</text>
        <view v-for="(r, i) in relText(c)" :key="i" class="small mt8">{{ r.target }}（{{ r.relation }}）{{ r.info_gap ? ' · 信息差：' + r.info_gap : '' }}</view>
      </view>
    </view>

    <SheetModal v-if="showSheet" :title="editingId ? '编辑人物' : '新增人物'" @close="showSheet = false">
      <view class="field"><text class="field-label">姓名</text><input class="input" :maxlength="-1" v-model="form.name" /></view>
      <view class="field"><text class="field-label">别名</text><input class="input" :maxlength="-1" v-model="form.alias" /></view>
      <view class="field">
        <text class="field-label">角色定位</text>
        <picker :range="RELATION_ROLES" :value="roleIndex" @change="onRoleChange">
          <view class="input">{{ RELATION_ROLES[roleIndex] }}</view>
        </picker>
      </view>
      <view class="field"><text class="field-label">年龄</text><input class="input" :maxlength="-1" v-model="form.age" /></view>
      <view class="field"><text class="field-label">形容描述（外貌穿着）</text><textarea class="textarea" :maxlength="-1" v-model="form.appearance" /></view>
      <view class="field"><text class="field-label">神态</text><textarea class="textarea" :maxlength="-1" v-model="form.expression" /></view>
      <view class="field"><text class="field-label">肢体</text><textarea class="textarea" :maxlength="-1" v-model="form.body_language" /></view>
      <view class="field"><text class="field-label">体感</text><textarea class="textarea" :maxlength="-1" v-model="form.physical" /></view>
      <view class="field"><text class="field-label">心里感受</text><textarea class="textarea" :maxlength="-1" v-model="form.psychology" /></view>
      <view class="field">
        <text class="field-label">人物弧光（JSON 数组）</text>
        <textarea class="textarea" :maxlength="-1" v-model="form.arc" placeholder='[{"stage":"第一幕","state":"..."}]' />
      </view>
      <view class="field">
        <text class="field-label">关系网（JSON 数组）</text>
        <textarea class="textarea" :maxlength="-1" v-model="form.relations" placeholder='[{"target":"某人","relation":"对手","info_gap":"..."}]' />
      </view>
      <view class="field">
        <text class="field-label">状态快照（JSON 对象，可选）</text>
        <textarea class="textarea" :maxlength="-1" v-model="form.snapshot" placeholder='{"位置":"...","情绪":"..."}' />
      </view>
      <view class="btn primary block" :class="{ disabled: busy }" @tap="save">{{ busy ? '保存中…' : '保存' }}</view>
    </SheetModal>
  </view>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { api, errorText, toast, confirmModal } from '@/api/http'
import { RELATION_ROLES } from '@/api/constants'
import SheetModal from './SheetModal.vue'

const props = defineProps<{ projectId: number }>()
const emit = defineEmits(['changed'])

const characters = ref<any[]>([])
const generating = ref(false)
const genInstruction = ref('')
const genCount = ref(2)
const showSheet = ref(false)
const editingId = ref<number | null>(null)
const busy = ref(false)
const roleIndex = ref(0)

const emptyForm = () => ({
  name: '', alias: '', role: '主角', age: '', appearance: '', expression: '',
  body_language: '', physical: '', psychology: '', arc: '', relations: '', snapshot: '',
})
const form = reactive<any>(emptyForm())

function arcText(c: any) {
  return Array.isArray(c.arc) ? c.arc : []
}
function relText(c: any) {
  return Array.isArray(c.relations) ? c.relations : []
}
function onGenCount(e: any) { genCount.value = Number(e.detail.value) }

async function load() {
  try {
    characters.value = await api.get(`/api/projects/${props.projectId}/characters`)
  } catch (e) {
    toast(errorText(e))
  }
}

async function generate() {
  if (generating.value) return
  generating.value = true
  try {
    const res: any = await api.post(`/api/projects/${props.projectId}/characters/generate`, {
      instruction: genInstruction.value, count: genCount.value,
    })
    toast(`新增 ${res.created?.length || 0} 个人物`, 'success')
    await load()
    emit('changed')
  } catch (e) {
    toast(errorText(e))
  } finally {
    generating.value = false
  }
}

function openNew() {
  editingId.value = null
  Object.assign(form, emptyForm())
  roleIndex.value = 0
  showSheet.value = true
}

function openEdit(c: any) {
  editingId.value = c.id
  Object.assign(form, {
    name: c.name || '', alias: c.alias || '', role: c.role || '主角', age: c.age || '',
    appearance: c.appearance || '', expression: c.expression || '', body_language: c.body_language || '',
    physical: c.physical || '', psychology: c.psychology || '',
    arc: c.arc && c.arc.length ? JSON.stringify(c.arc, null, 2) : '',
    relations: c.relations && c.relations.length ? JSON.stringify(c.relations, null, 2) : '',
    snapshot: c.snapshot && Object.keys(c.snapshot).length ? JSON.stringify(c.snapshot, null, 2) : '',
  })
  const idx = RELATION_ROLES.indexOf(form.role)
  roleIndex.value = idx < 0 ? 0 : idx
  showSheet.value = true
}

function onRoleChange(e: any) {
  roleIndex.value = Number(e.detail.value)
  form.role = RELATION_ROLES[roleIndex.value] || '其他'
}

function parseJsonField(text: string, fallback: any, label: string) {
  if (!text || !text.trim()) return fallback
  try {
    return JSON.parse(text)
  } catch {
    toast(`${label} JSON 格式有误`)
    throw new Error('json')
  }
}

async function save() {
  if (!form.name.trim()) {
    toast('请填写姓名')
    return
  }
  let arc: any
  let relations: any
  let snapshot: any
  try {
    arc = parseJsonField(form.arc, [], '人物弧光')
    relations = parseJsonField(form.relations, [], '关系网')
    snapshot = parseJsonField(form.snapshot, {}, '状态快照')
  } catch {
    return
  }
  busy.value = true
  try {
    const payload = {
      name: form.name.trim(), alias: form.alias, role: form.role, age: form.age,
      appearance: form.appearance, expression: form.expression, body_language: form.body_language,
      physical: form.physical, psychology: form.psychology, arc, relations, snapshot,
    }
    if (editingId.value) {
      await api.patch(`/api/characters/${editingId.value}`, payload)
    } else {
      await api.post(`/api/projects/${props.projectId}/characters`, payload)
    }
    showSheet.value = false
    toast('已保存', 'success')
    await load()
    emit('changed')
  } catch (e) {
    toast(errorText(e))
  } finally {
    busy.value = false
  }
}

async function remove(c: any) {
  const ok = await confirmModal(`删除人物「${c.name}」？`)
  if (!ok) return
  try {
    await api.del(`/api/characters/${c.id}`)
    await load()
    emit('changed')
  } catch (e) {
    toast(errorText(e))
  }
}

onMounted(load)
</script>

<style scoped>
.kv { margin-bottom: 4rpx; }
.k { color: #8a8172; margin-right: 8rpx; }
</style>
