<template>
  <el-dialog
    v-model="visible"
    title="文件夹规则配置"
    width="50%"
    :close-on-click-modal="false"
    :before-close="handleClose"
  >
    <div class="folder-rule-config">
      <!-- 规则说明 -->
      <div class="rule-intro">
        <el-alert
          title="文件夹层级规则配置"
          type="info"
          :closable="false"
          description="配置文件整理时的文件夹层级结构，文件将根据此规则自动整理到对应的文件夹中。"
        />
      </div>
      
      <!-- 规则预览 -->
      <div class="rule-preview">
        <h3>预览结果</h3>
        <div class="preview-path">
          <el-tag v-for="(level, index) in folderPathPreview" :key="index" class="path-level">
            {{ level }}
          </el-tag>
          <span class="filename">示例文件.jpg</span>
        </div>
      </div>
      
      <!-- 规则配置 -->
      <div class="rule-configuration">
        <h3>层级配置</h3>
        
        <!-- 规则列表 -->
        <draggable v-model="rules" handle=".drag-handle" item-key="id">
          <template #item="{ element }">
            <div class="rule-item">
              <div class="drag-handle">
                <el-icon><Rank /></el-icon>
              </div>
              
              <div class="rule-level">
                <el-select v-model="element.type" @change="updateRulePreview">
                  <el-option label="GPS地点名称" value="location" />
                  <el-option label="年" value="year" />
                  <el-option label="月" value="month" />
                  <el-option label="日" value="day" />
                  <el-option label="时" value="hour" />
                  <el-option label="文件类型" value="filetype" />
                  <el-option label="自定义文本" value="custom" />
                </el-select>
              </div>
              
              <div class="rule-format" v-if="element.type !== 'custom'">
                <el-select v-model="element.format" @change="updateRulePreview">
                  <template v-if="element.type === 'year'">
                    <el-option label="2025" value="year2025" />
                    <el-option label="2025年" value="year2025cn" />
                  </template>
                  <template v-else-if="element.type === 'month'">
                    <el-option label="07" value="month07" />
                    <el-option label="7月" value="month7cn" />
                  </template>
                  <template v-else-if="element.type === 'day'">
                    <el-option label="12" value="day12" />
                    <el-option label="12日" value="day12cn" />
                  </template>
                  <template v-else-if="element.type === 'hour'">
                    <el-option label="16" value="hour16" />
                    <el-option label="16点" value="hour16cn" />
                  </template>
                  <template v-else-if="element.type === 'filetype'">
                    <el-option label="MP4" value="filetypeMP4" />
                    <el-option label="mp4" value="filetypemp4" />
                    <el-option label="视频" value="filetype视频" />
                  </template>
                  <template v-else-if="element.type === 'location'">
                    <el-option label="完整名称" value="location" />
                    <el-option label="省份" value="province" />
                    <el-option label="城市" value="city" />
                  </template>
                </el-select>
              </div>
              
              <div class="rule-custom" v-if="element.type === 'custom'">
                <el-input 
                  v-model="element.text" 
                  placeholder="输入自定义文件夹名称" 
                  @input="updateRulePreview"
                  maxlength="30"
                />
              </div>
              
              <div class="rule-action">
                <el-button 
                  type="danger" 
                  icon="Delete" 
                  circle 
                  size="small" 
                  @click="removeRule(element.id)"
                  :disabled="rules.length <= 1"
                />
              </div>
            </div>
          </template>
        </draggable>
        
        <!-- 添加规则按钮 -->
        <el-button 
          type="primary" 
          plain 
          @click="addRule"
          :disabled="rules.length >= 6"
          class="add-rule-btn"
        >
          <el-icon><Plus /></el-icon>
          添加层级
        </el-button>
        
        <!-- 其他选项 -->
        <div class="other-options">
          <h3>其他选项</h3>
          
          <el-form :model="options">
            <el-form-item label="操作方式">
              <el-radio-group v-model="options.operationType">
                <el-radio value="copy">复制文件</el-radio>
                <el-radio value="move">移动文件</el-radio>
              </el-radio-group>
            </el-form-item>
            
            <el-form-item label="包含文件类型">
              <el-checkbox-group v-model="options.includeFileTypes">
                <el-checkbox label="jpg">JPG</el-checkbox>
                <el-checkbox label="jpeg">JPEG</el-checkbox>
                <el-checkbox label="png">PNG</el-checkbox>
                <el-checkbox label="raw">RAW</el-checkbox>
                <el-checkbox label="mp4">MP4</el-checkbox>
                <el-checkbox label="mov">MOV</el-checkbox>
                <el-checkbox label="avi">AVI</el-checkbox>
              </el-checkbox-group>
            </el-form-item>
            
            <el-form-item label="文件命名规则">
              <el-select v-model="options.namingRule">
                <el-option label="原文件名" value="original" />
                <el-option label="日期时间" value="datetime" />
                <el-option label="自定义格式" value="custom" />
              </el-select>
              <el-input 
                v-if="options.namingRule === 'custom'"
                v-model="options.customNamingFormat" 
                placeholder="例如: {datetime}_IMG"
                class="naming-input"
              />
            </el-form-item>
            
            <el-form-item>
              <el-switch
                v-model="options.createThumbnail"
                active-text="生成缩略图"
                inactive-text="不生成缩略图"
              />
            </el-form-item>
            
            <el-form-item>
              <el-switch
                v-model="options.organizeBursts"
                active-text="整理连拍照片"
                inactive-text="不整理连拍照片"
              />
            </el-form-item>
          </el-form>
        </div>
      </div>
    </div>
    
    <template #footer>
      <el-button @click="handleClose">取消</el-button>
      <el-button type="primary" @click="saveConfig">保存配置</el-button>
    </template>
  </el-dialog>
</template>

<script>
import { ref, computed, watch } from 'vue'
import { Rank, Plus, Delete } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import draggable from 'vuedraggable'

export default {
  name: 'FolderRuleConfig',
  components: {
    Rank,
    Plus,
    Delete,
    draggable
  },
  props: {
    modelValue: {
      type: Boolean,
      default: false
    },
    initialConfig: {
      type: Object,
      default: () => ({})
    }
  },
  emits: ['update:modelValue', 'save', 'close'],
  setup(props, { emit }) {
    // 状态管理
    const visible = computed({
      get: () => props.modelValue,
      set: (value) => emit('update:modelValue', value)
    })
    
    // 规则数据
    const rules = ref([
      { id: 1, type: 'year', format: 'year2025cn' },
      { id: 2, type: 'month', format: 'month7cn' }
    ])
    
    // 其他选项
    const options = ref({
      operationType: 'copy',
      includeFileTypes: ['jpg', 'jpeg', 'png', 'raw', 'mp4', 'mov'],
      namingRule: 'original',
      customNamingFormat: '{datetime}_IMG',
      createThumbnail: true,
      organizeBursts: true
    })
    
    // 文件夹路径预览
    const folderPathPreview = ref(['2025年', '7月'])
    
    // 监听初始配置变化
    watch(() => props.initialConfig, (newConfig) => {
      if (newConfig.rules) {
        rules.value = JSON.parse(JSON.stringify(newConfig.rules))
      }
      if (newConfig.options) {
        options.value = { ...options.value, ...newConfig.options }
      }
      updateRulePreview()
    }, { deep: true, immediate: true })
    
    // 更新规则预览
    const updateRulePreview = () => {
      folderPathPreview.value = rules.value.map(rule => {
        if (rule.type === 'location') {
          return rule.format === 'province' ? '河北' : rule.format === 'city' ? '石家庄' : '河北石家庄'
        } else if (rule.type === 'year') {
          return rule.format.includes('cn') ? '2025年' : '2025'
        } else if (rule.type === 'month') {
          return rule.format.includes('cn') ? '7月' : '07'
        } else if (rule.type === 'day') {
          return rule.format.includes('cn') ? '12日' : '12'
        } else if (rule.type === 'hour') {
          return rule.format.includes('cn') ? '16点' : '16'
        } else if (rule.type === 'filetype') {
          return rule.format.includes('MP4') ? 'MP4' : rule.format.includes('视频') ? '视频' : 'mp4'
        } else if (rule.type === 'custom') {
          return rule.text || '自定义文件夹'
        }
        return '未知'
      })
    }
    
    // 添加新规则
    const addRule = () => {
      const newId = Math.max(...rules.value.map(r => r.id), 0) + 1
      rules.value.push({ id: newId, type: 'day', format: 'day12cn' })
      updateRulePreview()
    }
    
    // 移除规则
    const removeRule = (id) => {
      const index = rules.value.findIndex(r => r.id === id)
      if (index > -1) {
        rules.value.splice(index, 1)
        updateRulePreview()
      }
    }
    
    // 保存配置
    const saveConfig = () => {
      // 验证配置
      if (!validateConfig()) return
      
      // 构建配置对象
      const config = {
        rules: [...rules.value],
        options: { ...options.value }
      }
      
      // 触发保存事件
      emit('save', config)
      
      // 显示成功消息
      ElMessage.success('配置已保存')
      
      // 关闭对话框
      visible.value = false
    }
    
    // 验证配置
    const validateConfig = () => {
      // 检查是否有至少一个规则
      if (rules.value.length === 0) {
        ElMessage.error('请至少添加一个文件夹层级')
        return false
      }
      
      // 检查自定义文本
      for (const rule of rules.value) {
        if (rule.type === 'custom' && (!rule.text || !rule.text.trim())) {
          ElMessage.error('自定义文件夹名称不能为空')
          return false
        }
      }
      
      // 检查文件类型
      if (options.value.includeFileTypes.length === 0) {
        ElMessage.error('请至少选择一种文件类型')
        return false
      }
      
      return true
    }
    
    // 关闭对话框
    const handleClose = () => {
      // 检查是否有未保存的更改
      if (hasChanges()) {
        ElMessageBox.confirm(
          '您有未保存的配置，确定要关闭吗？',
          '提示',
          {
            confirmButtonText: '确定',
            cancelButtonText: '取消',
            type: 'warning'
          }
        ).then(() => {
          visible.value = false
          emit('close')
        }).catch(() => {
          // 取消关闭
        })
      } else {
        visible.value = false
        emit('close')
      }
    }
    
    // 检查是否有更改
    const hasChanges = () => {
      // 简单实现，实际应该与初始配置比较
      return true
    }
    
    // 初始化
    updateRulePreview()
    
    return {
      visible,
      rules,
      options,
      folderPathPreview,
      updateRulePreview,
      addRule,
      removeRule,
      saveConfig,
      handleClose
    }
  }
}
</script>

<style scoped>
.folder-rule-config {
  max-height: 60vh;
  overflow-y: auto;
}

.rule-intro {
  margin-bottom: 20px;
}

.rule-preview {
  margin-bottom: 25px;
}

.rule-preview h3,
.rule-configuration h3,
.other-options h3 {
  font-size: 16px;
  color: #303133;
  margin-bottom: 15px;
  font-weight: 500;
}

.preview-path {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  padding: 10px;
  background-color: #f5f7fa;
  border-radius: 4px;
  min-height: 40px;
}

.path-level {
  cursor: default;
}

.filename {
  color: #606266;
  font-style: italic;
}

/* 规则项样式 */
.rule-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px;
  background-color: #f9f9f9;
  border: 1px solid #ebeef5;
  border-radius: 4px;
  margin-bottom: 10px;
}

.drag-handle {
  cursor: move;
  color: #c0c4cc;
  padding: 4px;
}

.rule-level {
  min-width: 120px;
}

.rule-format,
.rule-custom {
  flex: 1;
}

.rule-action {
  flex-shrink: 0;
}

.add-rule-btn {
  margin-top: 15px;
  margin-bottom: 30px;
  width: 100%;
}

.other-options {
  border-top: 1px solid #ebeef5;
  padding-top: 20px;
  margin-top: 10px;
}

.naming-input {
  margin-top: 10px;
  width: 100%;
}

/* 自定义样式 */
.el-form-item {
  margin-bottom: 24px;
}

/* 响应式设计 */
@media screen and (max-width: 768px) {
  .rule-item {
    flex-wrap: wrap;
  }
  
  .rule-level {
    width: 100%;
    min-width: auto;
  }
  
  .rule-format,
  .rule-custom {
    width: calc(100% - 60px);
  }
}
</style>