<template>
  <div class="tasks-container">
    <!-- 任务操作栏 -->
    <div class="task-actions">
      <el-button type="primary" @click="showScanTaskDialog = true">
        <el-icon><Folder /></el-icon>
        文件夹扫描
      </el-button>
      <el-button type="primary" @click="showBurstTaskDialog = true">
        <el-icon><Picture /></el-icon>
        连拍检测
      </el-button>
      <el-button @click="loadTasks">
        <el-icon><Refresh /></el-icon>
        刷新任务
      </el-button>
    </div>
    
    <!-- 任务列表 -->
    <div class="tasks-list">
      <el-card v-loading="loading">
        <template #header>
          <div class="card-header">
            <span>任务列表</span>
            <el-dropdown @command="handleFilter">
              <span class="el-dropdown-link">
                筛选任务 <el-icon class="el-icon--right"><ArrowDown /></el-icon>
              </span>
              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item command="all">全部任务</el-dropdown-item>
                  <el-dropdown-item command="running">运行中</el-dropdown-item>
                  <el-dropdown-item command="completed">已完成</el-dropdown-item>
                  <el-dropdown-item command="failed">已失败</el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
          </div>
        </template>
        
        <el-table
          :data="filteredTasks"
          style="width: 100%"
          :row-class-name="tableRowClassName"
        >
          <el-table-column prop="id" label="任务ID" width="80" />
          <el-table-column prop="task_type" label="任务类型" width="120">
            <template #default="{ row }">
              <el-tag :type="getTaskTypeTagType(row.task_type)">
                {{ getTaskTypeName(row.task_type) }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="status" label="状态" width="100">
            <template #default="{ row }">
              <el-tag :type="getStatusTagType(row.status)">
                {{ getStatusName(row.status) }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="progress" label="进度" width="150">
            <template #default="{ row }">
              <div v-if="row.status === 'running'">
                <el-progress :percentage="row.progress" :stroke-width="8" />
              </div>
              <div v-else>
                {{ row.progress.toFixed(1) }}%
              </div>
            </template>
          </el-table-column>
          <el-table-column prop="source_path" label="源路径" show-overflow-tooltip />
          <el-table-column prop="target_path" label="目标路径" show-overflow-tooltip />
          <el-table-column prop="created_time" label="创建时间" width="180">
            <template #default="{ row }">
              {{ formatDateTime(row.created_time) }}
            </template>
          </el-table-column>
          <el-table-column prop="completed_time" label="完成时间" width="180">
            <template #default="{ row }">
              {{ row.completed_time ? formatDateTime(row.completed_time) : '-' }}
            </template>
          </el-table-column>
          <el-table-column label="操作" width="120" fixed="right">
            <template #default="{ row }">
              <el-button type="text" @click="viewTaskDetails(row)" disabled="row.status !== 'running'">
                查看进度
              </el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-card>
    </div>
    
    <!-- 文件夹扫描任务对话框 -->
    <el-dialog
      v-model="showScanTaskDialog"
      title="创建文件夹扫描任务"
      width="60%"
      :before-close="handleDialogClose"
    >
      <el-form :model="scanTaskForm" :rules="scanTaskRules" ref="scanTaskFormRef" label-width="120px">
        <el-form-item label="源路径" prop="source_path">
          <el-input v-model="scanTaskForm.source_path" placeholder="请输入源文件夹路径" />
        </el-form-item>
        <el-form-item label="目标路径" prop="target_path">
          <el-input v-model="scanTaskForm.target_path" placeholder="请输入目标文件夹路径" />
        </el-form-item>
        <el-form-item label="文件类型">
          <el-checkbox-group v-model="scanTaskForm.file_types">
            <el-checkbox label="jpg">JPG</el-checkbox>
            <el-checkbox label="jpeg">JPEG</el-checkbox>
            <el-checkbox label="png">PNG</el-checkbox>
            <el-checkbox label="gif">GIF</el-checkbox>
            <el-checkbox label="mp4">MP4</el-checkbox>
            <el-checkbox label="mov">MOV</el-checkbox>
            <el-checkbox label="avi">AVI</el-checkbox>
          </el-checkbox-group>
        </el-form-item>
        <el-form-item label="文件夹规则">
          <div class="folder-rules">
            <div v-for="(rule, index) in scanTaskForm.folder_rules" :key="index" class="rule-item">
              <el-select v-model="rule.type" placeholder="选择规则类型" class="rule-type">
                <el-option label="文件类型" value="filetype" />
                <el-option label="GPS地点" value="location" />
                <el-option label="年份" value="year" />
                <el-option label="月份" value="month" />
                <el-option label="日期" value="day" />
                <el-option label="小时" value="hour" />
                <el-option label="自定义文本" value="custom" />
              </el-select>
              <el-input
                v-if="rule.type === 'custom'"
                v-model="rule.text"
                placeholder="请输入自定义文本"
                class="rule-text"
              />
              <el-button
                type="danger"
                icon="el-icon-delete"
                circle
                size="small"
                @click="removeRule(index)"
                :disabled="scanTaskForm.folder_rules.length <= 1"
              />
            </div>
            <el-button type="primary" @click="addRule" size="small" style="margin-top: 10px;">
              <el-icon><Plus /></el-icon>
              添加规则
            </el-button>
          </div>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showScanTaskDialog = false">取消</el-button>
        <el-button type="primary" @click="submitScanTask">确定</el-button>
      </template>
    </el-dialog>
    
    <!-- 连拍检测任务对话框 -->
    <el-dialog
      v-model="showBurstTaskDialog"
      title="创建连拍检测任务"
      width="40%"
      :before-close="handleDialogClose"
    >
      <el-form :model="burstTaskForm" :rules="burstTaskRules" ref="burstTaskFormRef" label-width="120px">
        <el-form-item label="目标路径" prop="target_path">
          <el-input v-model="burstTaskForm.target_path" placeholder="请输入目标文件夹路径" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showBurstTaskDialog = false">取消</el-button>
        <el-button type="primary" @click="submitBurstTask">确定</el-button>
      </template>
    </el-dialog>
    
    <!-- 任务进度对话框 -->
    <el-dialog
      v-model="showProgressDialog"
      title="任务进度"
      width="40%"
      :close-on-click-modal="false"
    >
      <div v-if="currentTask" class="task-progress-info">
        <p><strong>任务ID：</strong>{{ currentTask.id }}</p>
        <p><strong>任务类型：</strong>{{ getTaskTypeName(currentTask.task_type) }}</p>
        <p><strong>当前状态：</strong>
          <el-tag :type="getStatusTagType(currentTask.status)">
            {{ getStatusName(currentTask.status) }}
          </el-tag>
        </p>
        <div class="progress-bar">
          <el-progress :percentage="currentTask.progress" :stroke-width="10" status="active" />
          <span class="progress-text">{{ currentTask.progress.toFixed(1) }}%</span>
        </div>
      </div>
      <template #footer>
        <el-button @click="showProgressDialog = false">关闭</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script>
import { ref, computed, onMounted } from 'vue'
import { Folder, Picture, Refresh, ArrowDown, Plus } from '@element-plus/icons-vue'
import api from '../services/api.js'

export default {
  name: 'Tasks',
  components: {
    Folder,
    Picture,
    Refresh,
    ArrowDown,
    Plus
  },
  setup() {
    // 状态管理
    const loading = ref(false)
    const tasks = ref([])
    const taskFilter = ref('all')
    
    // 对话框状态
    const showScanTaskDialog = ref(false)
    const showBurstTaskDialog = ref(false)
    const showProgressDialog = ref(false)
    const currentTask = ref(null)
    
    // 表单引用
    const scanTaskFormRef = ref(null)
    const burstTaskFormRef = ref(null)
    
    // 扫描任务表单
    const scanTaskForm = ref({
      source_path: '',
      target_path: '',
      file_types: ['jpg', 'jpeg', 'png', 'mp4', 'mov'],
      folder_rules: [
        { type: 'filetype' },
        { type: 'year' },
        { type: 'month' }
      ]
    })
    
    // 连拍检测任务表单
    const burstTaskForm = ref({
      target_path: ''
    })
    
    // 表单验证规则
    const scanTaskRules = {
      source_path: [
        { required: true, message: '请输入源路径', trigger: 'blur' }
      ],
      target_path: [
        { required: true, message: '请输入目标路径', trigger: 'blur' }
      ]
    }
    
    const burstTaskRules = {
      target_path: [
        { required: true, message: '请输入目标路径', trigger: 'blur' }
      ]
    }
    
    // 加载任务列表
    const loadTasks = async () => {
      loading.value = true
      try {
        const data = await api.getTasks()
        tasks.value = data
      } catch (error) {
        console.error('Failed to load tasks:', error)
      } finally {
        loading.value = false
      }
    }
    
    // 筛选任务
    const filteredTasks = computed(() => {
      if (taskFilter.value === 'all') {
        return tasks.value
      }
      return tasks.value.filter(task => task.status === taskFilter.value)
    })
    
    // 处理筛选
    const handleFilter = (command) => {
      taskFilter.value = command
    }
    
    // 表格行样式
    const tableRowClassName = ({ row }) => {
      if (row.status === 'running') return 'running-row'
      if (row.status === 'completed') return 'completed-row'
      if (row.status === 'failed') return 'failed-row'
      return ''
    }
    
    // 获取任务类型名称
    const getTaskTypeName = (type) => {
      const typeMap = {
        'scan': '文件夹扫描',
        'burst': '连拍检测'
      }
      return typeMap[type] || type
    }
    
    // 获取任务类型标签样式
    const getTaskTypeTagType = (type) => {
      const typeMap = {
        'scan': 'primary',
        'burst': 'success'
      }
      return typeMap[type] || 'info'
    }
    
    // 获取状态名称
    const getStatusName = (status) => {
      const statusMap = {
        'pending': '等待中',
        'running': '运行中',
        'completed': '已完成',
        'failed': '已失败'
      }
      return statusMap[status] || status
    }
    
    // 获取状态标签样式
    const getStatusTagType = (status) => {
      const statusMap = {
        'pending': 'warning',
        'running': 'primary',
        'completed': 'success',
        'failed': 'danger'
      }
      return statusMap[status] || 'info'
    }
    
    // 添加规则
    const addRule = () => {
      scanTaskForm.value.folder_rules.push({ type: 'filetype' })
    }
    
    // 移除规则
    const removeRule = (index) => {
      if (scanTaskForm.value.folder_rules.length > 1) {
        scanTaskForm.value.folder_rules.splice(index, 1)
      }
    }
    
    // 提交扫描任务
    const submitScanTask = async () => {
      if (!scanTaskFormRef.value) return
      
      await scanTaskFormRef.value.validate(async (valid) => {
        if (valid) {
          try {
            await api.createScanTask({
              source_path: scanTaskForm.value.source_path,
              target_path: scanTaskForm.value.target_path,
              folder_rules: scanTaskForm.value.folder_rules,
              file_types: scanTaskForm.value.file_types
            })
            
            // 关闭对话框并重置表单
            showScanTaskDialog.value = false
            scanTaskFormRef.value.resetFields()
            
            // 重新加载任务列表
            loadTasks()
            
            // 显示成功消息
            console.log('扫描任务创建成功')
          } catch (error) {
            console.error('Failed to create scan task:', error)
          }
        }
      })
    }
    
    // 提交连拍检测任务
    const submitBurstTask = async () => {
      if (!burstTaskFormRef.value) return
      
      await burstTaskFormRef.value.validate(async (valid) => {
        if (valid) {
          try {
            await api.createBurstTask({
              target_path: burstTaskForm.value.target_path
            })
            
            // 关闭对话框并重置表单
            showBurstTaskDialog.value = false
            burstTaskFormRef.value.resetFields()
            
            // 重新加载任务列表
            loadTasks()
            
            // 显示成功消息
            console.log('连拍检测任务创建成功')
          } catch (error) {
            console.error('Failed to create burst task:', error)
          }
        }
      })
    }
    
    // 查看任务详情
    const viewTaskDetails = async (task) => {
      currentTask.value = task
      showProgressDialog.value = true
      
      // 定时更新进度
      const intervalId = setInterval(async () => {
        try {
          const progress = await api.getTaskProgress(task.id)
          currentTask.value.progress = progress.progress
          currentTask.value.status = progress.status
          
          // 如果任务完成，清除定时器
          if (progress.status === 'completed' || progress.status === 'failed') {
            clearInterval(intervalId)
          }
        } catch (error) {
          console.error('Failed to get task progress:', error)
          clearInterval(intervalId)
        }
      }, 1000)
      
      // 监听对话框关闭，清除定时器
      const cleanup = () => {
        clearInterval(intervalId)
        document.removeEventListener('showProgressDialog-changed', cleanup)
      }
      document.addEventListener('showProgressDialog-changed', cleanup)
    }
    
    // 处理对话框关闭
    const handleDialogClose = () => {
      // 重置表单
      if (scanTaskFormRef.value) scanTaskFormRef.value.resetFields()
      if (burstTaskFormRef.value) burstTaskFormRef.value.resetFields()
    }
    
    // 格式化日期时间
    const formatDateTime = (datetimeStr) => {
      if (!datetimeStr) return ''
      const date = new Date(datetimeStr)
      return date.toLocaleString('zh-CN')
    }
    
    // 生命周期钩子
    onMounted(() => {
      loadTasks()
      
      // 监听刷新事件
      window.addEventListener('refresh-data', loadTasks)
    })
    
    return {
      loading,
      tasks,
      taskFilter,
      filteredTasks,
      showScanTaskDialog,
      showBurstTaskDialog,
      showProgressDialog,
      currentTask,
      scanTaskFormRef,
      burstTaskFormRef,
      scanTaskForm,
      burstTaskForm,
      scanTaskRules,
      burstTaskRules,
      handleFilter,
      tableRowClassName,
      getTaskTypeName,
      getTaskTypeTagType,
      getStatusName,
      getStatusTagType,
      addRule,
      removeRule,
      submitScanTask,
      submitBurstTask,
      viewTaskDetails,
      handleDialogClose,
      formatDateTime,
      loadTasks
    }
  }
}
</script>

<style scoped>
.tasks-container {
  height: 100%;
  display: flex;
  flex-direction: column;
}

/* 任务操作栏样式 */
.task-actions {
  display: flex;
  gap: 10px;
  margin-bottom: 20px;
}

/* 任务列表样式 */
.tasks-list {
  flex: 1;
  overflow: hidden;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.el-dropdown-link {
  cursor: pointer;
  color: #409EFF;
}

/* 表格行样式 */
:deep(.running-row) {
  background-color: #f0f9ff;
}

:deep(.completed-row) {
  background-color: #f0f9ff;
}

:deep(.failed-row) {
  background-color: #fef0f0;
}

/* 文件夹规则样式 */
.folder-rules {
  border: 1px dashed #dcdfe6;
  padding: 15px;
  border-radius: 4px;
  min-height: 100px;
}

.rule-item {
  display: flex;
  align-items: center;
  margin-bottom: 10px;
}

.rule-type {
  width: 120px;
  margin-right: 10px;
}

.rule-text {
  flex: 1;
  margin-right: 10px;
}

/* 任务进度对话框样式 */
.task-progress-info {
  padding: 20px 0;
}

.task-progress-info p {
  margin: 10px 0;
  color: #606266;
}

.progress-bar {
  margin-top: 20px;
  position: relative;
}

.progress-text {
  position: absolute;
  right: 0;
  top: -25px;
  color: #909399;
  font-size: 14px;
}

/* 响应式设计 */
@media screen and (max-width: 768px) {
  .task-actions {
    flex-wrap: wrap;
  }
  
  .rule-item {
    flex-direction: column;
    align-items: stretch;
  }
  
  .rule-type,
  .rule-text {
    width: 100%;
    margin-right: 0;
    margin-bottom: 10px;
  }
}
</style>