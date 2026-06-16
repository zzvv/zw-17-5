<template>
  <div>
    <el-row justify="space-between" class="mb-4" align="middle">
      <div>
        <el-select v-model="filterStatus" placeholder="活动状态" clearable style="width: 150px" class="mr-2" @change="load">
          <el-option label="草稿" value="draft" />
          <el-option label="报名中" value="registering" />
          <el-option label="报名截止" value="registration_closed" />
          <el-option label="进行中" value="ongoing" />
          <el-option label="已结束" value="completed" />
          <el-option label="已取消" value="cancelled" />
        </el-select>
        <el-select v-model="filterCommunity" placeholder="选择小区" clearable style="width: 200px" @change="load">
          <el-option v-for="c in communities" :key="c.id" :label="c.name" :value="c.id" />
        </el-select>
      </div>
      <el-button type="primary" @click="openCreateDialog" :icon="Plus" v-if="isStaff">发布活动</el-button>
    </el-row>

    <el-table :data="activities" border v-loading="loading">
      <el-table-column prop="title" label="活动名称" min-width="180" />
      <el-table-column prop="community.name" label="小区" width="120" />
      <el-table-column prop="activity_location" label="活动地点" min-width="150" />
      <el-table-column label="活动时间" width="320">
        <template #default="{ row }">
          <div>{{ formatDateTime(row.activity_start_time) }}</div>
          <div class="text-sm text-gray">至 {{ formatDateTime(row.activity_end_time) }}</div>
        </template>
      </el-table-column>
      <el-table-column label="报名时间" width="320">
        <template #default="{ row }">
          <div>{{ formatDateTime(row.registration_start_time) }}</div>
          <div class="text-sm text-gray">至 {{ formatDateTime(row.registration_end_time) }}</div>
        </template>
      </el-table-column>
      <el-table-column label="名额" width="120">
        <template #default="{ row }">
          <el-progress :percentage="row.max_participants ? Math.round(row.current_participants / row.max_participants * 100) : 0" :status="row.current_participants >= row.max_participants ? 'exception' : 'success'">
            <template #default="{ percentage }">
              <span class="text-sm">{{ row.current_participants }}/{{ row.max_participants }}</span>
            </template>
          </el-progress>
        </template>
      </el-table-column>
      <el-table-column label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="statusType(row.status)">{{ statusText(row.status) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="280" fixed="right">
        <template #default="{ row }">
          <el-button size="small" text @click="viewDetail(row)">详情</el-button>
          <el-button size="small" text type="primary" v-if="isStaff" @click="openEditDialog(row)">编辑</el-button>
          <el-button size="small" text type="success" v-if="row.status === 'registering' && !isStaff" @click="openRegisterDialog(row)">报名</el-button>
          <el-tooltip v-if="isStaff && row.status !== 'completed'" content="仅已结束的活动可导出参与名单" placement="top">
            <el-button size="small" text type="warning" disabled>导出名单</el-button>
          </el-tooltip>
          <el-button v-else-if="isStaff" size="small" text type="warning" @click="exportParticipants(row)">导出名单</el-button>
          <el-button size="small" text type="danger" v-if="isStaff" @click="delActivity(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="createDialogVisible" :title="editingActivity ? '编辑活动' : '发布活动'" width="700px">
      <el-form :model="activityForm" label-width="110px" ref="activityFormRef" :rules="activityRules">
        <el-form-item label="所属小区" prop="community_id">
          <el-select v-model="activityForm.community_id" style="width: 100%" :disabled="!!editingActivity">
            <el-option v-for="c in communities" :key="c.id" :label="c.name" :value="c.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="活动名称" prop="title">
          <el-input v-model="activityForm.title" placeholder="请输入活动名称" />
        </el-form-item>
        <el-form-item label="活动地点" prop="activity_location">
          <el-input v-model="activityForm.activity_location" placeholder="请输入活动地点" />
        </el-form-item>
        <el-form-item label="活动描述">
          <el-input v-model="activityForm.description" type="textarea" :rows="3" placeholder="请输入活动描述（可选）" />
        </el-form-item>
        <el-form-item label="活动时间" prop="activityTime">
          <el-date-picker v-model="activityForm.activityTime" type="datetimerange" range-separator="至" start-placeholder="开始时间" end-placeholder="结束时间" value-format="YYYY-MM-DD HH:mm:ss" style="width: 100%" />
        </el-form-item>
        <el-form-item label="报名时间" prop="registrationTime">
          <el-date-picker v-model="activityForm.registrationTime" type="datetimerange" range-separator="至" start-placeholder="开始时间" end-placeholder="结束时间" value-format="YYYY-MM-DD HH:mm:ss" style="width: 100%" />
        </el-form-item>
        <el-form-item label="人数上限" prop="max_participants">
          <el-input-number v-model="activityForm.max_participants" :min="1" :max="99999" />
        </el-form-item>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="联系人">
              <el-input v-model="activityForm.contact_name" placeholder="联系人姓名（可选）" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="联系电话">
              <el-input v-model="activityForm.contact_phone" placeholder="联系电话（可选）" />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
      <template #footer>
        <el-button @click="createDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitActivity">提交</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="registerDialogVisible" title="活动报名" width="500px">
      <el-form :model="registerForm" label-width="100px" ref="registerFormRef" :rules="registerRules">
        <el-alert v-if="currentActivity" :title="`活动：${currentActivity.title}`" type="info" :closable="false" class="mb-3" show-icon />
        <el-form-item label="姓名" prop="participant_name">
          <el-input v-model="registerForm.participant_name" />
        </el-form-item>
        <el-form-item label="电话" prop="participant_phone">
          <el-input v-model="registerForm.participant_phone" />
        </el-form-item>
        <el-form-item label="参与人数" prop="participant_count">
          <el-input-number v-model="registerForm.participant_count" :min="1" :max="currentActivity ? (currentActivity.max_participants - currentActivity.current_participants) : 10" />
          <span class="text-sm text-gray ml-2">剩余名额：{{ currentActivity ? (currentActivity.max_participants - currentActivity.current_participants) : 0 }}</span>
        </el-form-item>
        <el-form-item label="关联房屋">
          <el-select v-model="registerForm.house_id" clearable placeholder="选择房屋（可选）" style="width: 100%">
            <el-option v-for="h in houses" :key="h.id" :label="`${h.building?.name || ''}${h.unit_no}-${h.floor}层${h.room_no}`" :value="h.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="registerForm.remark" type="textarea" :rows="2" placeholder="备注（可选）" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="registerDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitRegister">确认报名</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="detailDialogVisible" :title="selectedActivity?.title || '活动详情'" width="800px">
      <el-descriptions :column="2" border v-if="selectedActivity" class="mb-4">
        <el-descriptions-item label="活动名称" :span="2">{{ selectedActivity.title }}</el-descriptions-item>
        <el-descriptions-item label="所属小区">{{ selectedActivity.community?.name }}</el-descriptions-item>
        <el-descriptions-item label="活动状态">
          <el-tag :type="statusType(selectedActivity.status)">{{ statusText(selectedActivity.status) }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="活动地点" :span="2">{{ selectedActivity.activity_location }}</el-descriptions-item>
        <el-descriptions-item label="活动开始">{{ formatDateTime(selectedActivity.activity_start_time) }}</el-descriptions-item>
        <el-descriptions-item label="活动结束">{{ formatDateTime(selectedActivity.activity_end_time) }}</el-descriptions-item>
        <el-descriptions-item label="报名开始">{{ formatDateTime(selectedActivity.registration_start_time) }}</el-descriptions-item>
        <el-descriptions-item label="报名结束">{{ formatDateTime(selectedActivity.registration_end_time) }}</el-descriptions-item>
        <el-descriptions-item label="当前报名">{{ selectedActivity.current_participants }} / {{ selectedActivity.max_participants }}</el-descriptions-item>
        <el-descriptions-item label="联系方式">{{ selectedActivity.contact_name }} {{ selectedActivity.contact_phone }}</el-descriptions-item>
        <el-descriptions-item label="活动描述" :span="2">{{ selectedActivity.description || '无' }}</el-descriptions-item>
      </el-descriptions>

      <el-divider v-if="isStaff">报名名单</el-divider>
      <div v-if="isStaff" class="mb-3">
        <el-tooltip v-if="selectedActivity && selectedActivity.status !== 'completed'" content="仅已结束的活动可导出参与名单" placement="top">
          <el-button size="small" type="success" disabled>导出名单</el-button>
        </el-tooltip>
        <el-button v-else size="small" type="success" @click="exportParticipants(selectedActivity)">导出名单</el-button>
      </div>
      <el-table :data="registrations" border v-if="isStaff" v-loading="regLoading" size="small">
        <el-table-column type="index" label="序号" width="60" />
        <el-table-column prop="participant_name" label="姓名" width="100" />
        <el-table-column prop="participant_phone" label="电话" width="120" />
        <el-table-column prop="participant_count" label="人数" width="70" />
        <el-table-column label="房屋" min-width="150">
          <template #default="{ row }">
            <span v-if="row.house">{{ row.house.building?.name || '' }}{{ row.house.unit_no }}-{{ row.house.floor }}层{{ row.house.room_no }}</span>
            <span v-else class="text-gray">-</span>
          </template>
        </el-table-column>
        <el-table-column prop="remark" label="备注" min-width="120">
          <template #default="{ row }">{{ row.remark || '-' }}</template>
        </el-table-column>
        <el-table-column label="报名时间" width="160">
          <template #default="{ row }">{{ formatDateTime(row.registered_at) }}</template>
        </el-table-column>
        <el-table-column label="状态" width="90">
          <template #default="{ row }">
            <el-tag v-if="row.is_cancelled" type="info">已取消</el-tag>
            <el-tag v-else-if="row.checked_in" type="success">已签到</el-tag>
            <el-tag v-else type="warning">未签到</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="100" v-if="isStaff">
          <template #default="{ row }">
            <el-button size="small" text type="success" :disabled="row.is_cancelled || row.checked_in" @click="checkIn(row)">签到</el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-divider v-if="!isStaff">我的报名记录</el-divider>
      <el-table :data="myRegistrations" border v-if="!isStaff" size="small">
        <el-table-column prop="participant_name" label="姓名" />
        <el-table-column prop="participant_count" label="人数" width="70" />
        <el-table-column label="报名时间" width="160">
          <template #default="{ row }">{{ formatDateTime(row.registered_at) }}</template>
        </el-table-column>
        <el-table-column label="状态" width="90">
          <template #default="{ row }">
            <el-tag v-if="row.is_cancelled" type="info">已取消</el-tag>
            <el-tag v-else type="success">已报名</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="100">
          <template #default="{ row }">
            <el-button size="small" text type="danger" :disabled="row.is_cancelled || selectedActivity?.status !== 'registering'" @click="cancelRegister(row)">取消报名</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { Plus } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import request from '../api/request.js'
import { useUserStore } from '../stores/user.js'

const userStore = useUserStore()
const isStaff = computed(() => ['admin', 'manager', 'staff'].includes(userStore.userInfo?.role))

const loading = ref(false)
const regLoading = ref(false)
const activities = ref([])
const communities = ref([])
const houses = ref([])

const filterStatus = ref('')
const filterCommunity = ref('')

const createDialogVisible = ref(false)
const editingActivity = ref(null)
const activityForm = ref({
  community_id: '',
  title: '',
  description: '',
  activity_location: '',
  activityTime: [],
  registrationTime: [],
  max_participants: 50,
  contact_name: '',
  contact_phone: ''
})
const activityFormRef = ref(null)
const activityRules = {
  community_id: [{ required: true, message: '请选择小区', trigger: 'change' }],
  title: [{ required: true, message: '请输入活动名称', trigger: 'blur' }],
  activity_location: [{ required: true, message: '请输入活动地点', trigger: 'blur' }],
  activityTime: [{ required: true, message: '请选择活动时间', trigger: 'change' }],
  registrationTime: [{ required: true, message: '请选择报名时间', trigger: 'change' }],
  max_participants: [{ required: true, message: '请输入人数上限', trigger: 'blur' }]
}

const registerDialogVisible = ref(false)
const currentActivity = ref(null)
const registerForm = ref({
  activity_id: null,
  participant_name: '',
  participant_phone: '',
  participant_count: 1,
  house_id: '',
  remark: ''
})
const registerFormRef = ref(null)
const registerRules = {
  participant_name: [{ required: true, message: '请输入姓名', trigger: 'blur' }],
  participant_phone: [{ required: true, message: '请输入电话', trigger: 'blur' }],
  participant_count: [{ required: true, message: '请输入参与人数', trigger: 'blur' }]
}

const detailDialogVisible = ref(false)
const selectedActivity = ref(null)
const registrations = ref([])
const myRegistrations = ref([])

function formatDateTime(d) {
  if (!d) return '-'
  return new Date(d).toLocaleString('zh-CN', { hour12: false })
}

function statusText(status) {
  const map = {
    draft: '草稿',
    registering: '报名中',
    registration_closed: '报名截止',
    ongoing: '进行中',
    completed: '已结束',
    cancelled: '已取消'
  }
  return map[status] || status
}

function statusType(status) {
  const map = {
    draft: 'info',
    registering: 'success',
    registration_closed: 'warning',
    ongoing: 'primary',
    completed: '',
    cancelled: 'danger'
  }
  return map[status] || ''
}

async function load() {
  loading.value = true
  const params = {}
  if (filterStatus.value) params.status = filterStatus.value
  if (filterCommunity.value) params.community_id = filterCommunity.value
  activities.value = await request.get('/activities', { params })
  loading.value = false
}

function openCreateDialog() {
  editingActivity.value = null
  activityForm.value = {
    community_id: communities.value[0]?.id || '',
    title: '',
    description: '',
    activity_location: '',
    activityTime: [],
    registrationTime: [],
    max_participants: 50,
    contact_name: '',
    contact_phone: ''
  }
  createDialogVisible.value = true
}

function openEditDialog(row) {
  editingActivity.value = row
  activityForm.value = {
    community_id: row.community_id,
    title: row.title,
    description: row.description || '',
    activity_location: row.activity_location,
    activityTime: [row.activity_start_time, row.activity_end_time],
    registrationTime: [row.registration_start_time, row.registration_end_time],
    max_participants: row.max_participants,
    contact_name: row.contact_name || '',
    contact_phone: row.contact_phone || ''
  }
  createDialogVisible.value = true
}

async function submitActivity() {
  await activityFormRef.value.validate()
  const data = {
    community_id: activityForm.value.community_id,
    title: activityForm.value.title,
    description: activityForm.value.description,
    activity_location: activityForm.value.activity_location,
    activity_start_time: activityForm.value.activityTime[0],
    activity_end_time: activityForm.value.activityTime[1],
    registration_start_time: activityForm.value.registrationTime[0],
    registration_end_time: activityForm.value.registrationTime[1],
    max_participants: activityForm.value.max_participants,
    contact_name: activityForm.value.contact_name,
    contact_phone: activityForm.value.contact_phone
  }
  if (editingActivity.value) {
    await request.put(`/activities/${editingActivity.value.id}`, data)
    ElMessage.success('更新成功')
  } else {
    await request.post('/activities', data)
    ElMessage.success('发布成功')
  }
  createDialogVisible.value = false
  load()
}

async function delActivity(row) {
  await ElMessageBox.confirm('确定删除该活动吗？删除后报名记录也将被清除。', '确认', { type: 'warning' })
  await request.delete(`/activities/${row.id}`)
  ElMessage.success('删除成功')
  load()
}

function openRegisterDialog(row) {
  currentActivity.value = row
  registerForm.value = {
    activity_id: row.id,
    participant_name: userStore.userInfo?.real_name || '',
    participant_phone: userStore.userInfo?.phone || '',
    participant_count: 1,
    house_id: '',
    remark: ''
  }
  registerDialogVisible.value = true
}

async function submitRegister() {
  await registerFormRef.value.validate()
  await request.post(`/activities/${currentActivity.value.id}/register`, registerForm.value)
  ElMessage.success('报名成功')
  registerDialogVisible.value = false
  load()
}

async function viewDetail(row) {
  selectedActivity.value = row
  detailDialogVisible.value = true
  if (isStaff.value) {
    await loadRegistrations(row.id)
  } else {
    await loadMyRegistrations()
  }
}

async function loadRegistrations(activityId) {
  regLoading.value = true
  registrations.value = await request.get(`/activities/${activityId}/registrations`, { params: { include_cancelled: true } })
  regLoading.value = false
}

async function loadMyRegistrations() {
  const all = await request.get('/activities/registrations/my')
  myRegistrations.value = all.filter(r => r.activity_id === selectedActivity.value?.id)
}

async function cancelRegister(row) {
  await ElMessageBox.confirm('确定取消报名吗？', '确认', { type: 'warning' })
  await request.post(`/activities/registrations/${row.id}/cancel`)
  ElMessage.success('取消成功')
  load()
  loadMyRegistrations()
}

async function checkIn(row) {
  await request.post(`/activities/registrations/${row.id}/checkin`)
  ElMessage.success('签到成功')
  loadRegistrations(selectedActivity.value.id)
}

async function exportParticipants(row) {
  try {
    const res = await request.get(`/activities/${row.id}/export`, { responseType: 'blob' })
    const blob = new Blob([res], { type: 'text/csv;charset=utf-8-sig' })
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    const filename = `activity_${row.id}_participants_${Date.now()}.csv`
    link.download = filename
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    window.URL.revokeObjectURL(url)
    ElMessage.success('导出成功')
  } catch (e) {
    ElMessage.error('导出失败')
  }
}

onMounted(async () => {
  communities.value = await request.get('/communities')
  if (!isStaff.value) {
    houses.value = await request.get('/houses')
  }
  load()
})
</script>

<style scoped>
.mb-3 { margin-bottom: 12px; }
.mb-4 { margin-bottom: 16px; }
.mr-2 { margin-right: 8px; }
.ml-2 { margin-left: 8px; }
.text-sm { font-size: 12px; }
.text-gray { color: #909399; }
</style>
