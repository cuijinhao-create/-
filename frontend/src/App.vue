<script setup lang="ts">
import { ref, nextTick } from 'vue'
import axios from 'axios'
import { ElMessage } from 'element-plus'
import * as echarts from 'echarts'
import { Monitor, DataLine, Check, Search, Document } from '@element-plus/icons-vue'

// ================= 基础逻辑 =================
const activeIndex = ref('1-1')

const handleSelect = (key: string) => {
  activeIndex.value = key
  if (key === '1-2') fetchHistory()
  if (key === '2') nextTick(() => { initCharts() })
}

// ================= 图片检测逻辑 =================
const imgTaskName = ref('')
const fileInput = ref<HTMLInputElement | null>(null)
const selectedFile = ref<File | null>(null)
const imgResult = ref({ label: '', url: '', risk: '', advice: '' })
const isImgLoading = ref(false)

const triggerImgUpload = () => fileInput.value?.click()
const onImgChange = (e: Event) => {
  const target = e.target as HTMLInputElement
  if (target.files && target.files.length > 0) {
    selectedFile.value = target.files[0]
    imgResult.value.url = ''
    if (!imgTaskName.value) imgTaskName.value = '图片检测_' + new Date().getTime().toString().slice(-6)
  }
}
const submitImage = async () => {
  if (!selectedFile.value) return ElMessage.warning('请先选择图片！')
  if (!imgTaskName.value) return ElMessage.warning('请输入任务名称！')

  isImgLoading.value = true
  const formData = new FormData()
  formData.append('task_name', imgTaskName.value)
  formData.append('image', selectedFile.value)

  try {
    const res = await axios.post('http://127.0.0.1:8000/api/detect/', formData)
    imgResult.value = {
      label: res.data.label,
      risk: res.data.risk_level,
      advice: res.data.advice,
      url: res.data.image_url + '?t=' + new Date().getTime()
    }
    ElMessage.success('任务检测完成！')
  } catch (error) {
    ElMessage.error('图片检测失败！')
  } finally {
    isImgLoading.value = false
  }
}

// ================= 视频检测逻辑 =================
const vidTaskName = ref('')
const videoInput = ref<HTMLInputElement | null>(null)
const selectedVideo = ref<File | null>(null)
const vidResult = ref({ label: '', url: '', risk: '', advice: '' })
const isVideoLoading = ref(false)

const triggerVideoUpload = () => videoInput.value?.click()
const onVideoChange = (e: Event) => {
  const target = e.target as HTMLInputElement
  if (target.files && target.files.length > 0) {
    selectedVideo.value = target.files[0]
    vidResult.value.url = ''
    if (!vidTaskName.value) vidTaskName.value = '视频产线监控_' + new Date().getTime().toString().slice(-6)
  }
}
const submitVideo = async () => {
  if (!selectedVideo.value) return ElMessage.warning('请先选择视频！')
  if (!vidTaskName.value) return ElMessage.warning('请输入任务名称！')

  isVideoLoading.value = true
  const formData = new FormData()
  formData.append('task_name', vidTaskName.value)
  formData.append('video', selectedVideo.value)

  try {
    ElMessage.info('视频任务已提交，后台正在逐帧分析中...')
    const res = await axios.post('http://127.0.0.1:8000/api/detect-video/', formData)
    vidResult.value = {
      label: res.data.label,
      risk: res.data.risk_level,
      advice: res.data.advice,
      url: res.data.video_url + '?t=' + new Date().getTime()
    }
    ElMessage.success('视频分析任务圆满完成！')
  } catch (error) {
    ElMessage.error('视频处理失败！')
  } finally {
    isVideoLoading.value = false
  }
}

// ================= 历史记录与搜索 =================
const historyList = ref<any[]>([])
const searchQuery = ref('')
const fetchHistory = async () => {
  try {
    const res = await axios.get('http://127.0.0.1:8000/api/history/', {
      params: { search: searchQuery.value }
    })
    historyList.value = res.data.history
  } catch (error) {
    ElMessage.error('获取历史记录失败')
  }
}

// ================= 删除历史记录 =================
const deleteRecord = async (id: number) => {
  try {
    await axios.delete(`http://127.0.0.1:8000/api/history/${id}/`)
    ElMessage.success('删除成功！相关文件已清理。')
    fetchHistory()
    initCharts()
  } catch (error) {
    ElMessage.error('删除失败，请检查网络或后台接口。')
  }
}

// ================= 任务详情与导出 =================
const detailVisible = ref(false)
const currentTask = ref<any>({})

// 🌟 唯一增加的：极其稳妥的路径补全函数
const fixUrl = (url: string) => {
  if (!url) return ''
  if (url.startsWith('http')) return url
  // 确保以 / 开头
  let path = url.startsWith('/') ? url : '/' + url
  // 确保包含 /media/
  if (!path.startsWith('/media/')) {
    path = '/media' + path
  }
  return 'http://127.0.0.1:8000' + path
}

const openTaskDetail = (task: any) => {
  currentTask.value = { ...task }

  // 🌟 重点修复：兼容你后端的字段名，并自动补全 http://127.0.0.1:8000
  const rawOrigUrl = task.orig_url || task.original_file_path
  const rawResUrl = task.res_url || task.image

  currentTask.value.orig_url = fixUrl(rawOrigUrl)
  currentTask.value.res_url = fixUrl(rawResUrl)

  detailVisible.value = true
}

const downloadReport = (task: any) => {
  const content = `晶圆缺陷检测报告\n\n任务名称: ${task.task_name}\n检测类型: ${task.detect_type}\n原始文件: ${task.original_file_name}\n创建时间: ${task.created_at}\n\n---- 检测结果 ----\n缺陷类型: ${task.defect_label}\n缺陷数量: ${task.defect_count}处\n平均置信度: ${(task.confidence * 100).toFixed(2)}%\n风险等级: ${task.risk_level}\n\n专家建议: ${task.advice}\n`
  const blob = new Blob([content], { type: 'text/plain;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = `检测报告_${task.task_name}.txt`
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  ElMessage.success('报告导出成功！')
}

// ================= 大屏统计 =================
const totalDetects = ref(0)
const initCharts = async () => {
  try {
    const res = await axios.get('http://127.0.0.1:8000/api/statistics/')
    totalDetects.value = res.data.total_count
    echarts.init(document.getElementById('pie-chart')!).setOption({
      title: { text: '异常缺陷占比', left: 'center' },
      tooltip: { trigger: 'item' },
      series: [{ type: 'pie', radius: '55%', data: res.data.pie_data }]
    })
    echarts.init(document.getElementById('line-chart')!).setOption({
      title: { text: '产线任务趋势', left: 'center' },
      tooltip: { trigger: 'axis' },
      xAxis: { type: 'category', data: res.data.line_data.dates },
      yAxis: { type: 'value' },
      series: [{ data: res.data.line_data.counts, type: 'line', areaStyle: {} }]
    })
  } catch (error) { }
}
</script>

<template>
  <div class="common-layout">
    <el-container style="height: 100vh;">
      <el-aside width="220px" style="background-color: #304156;">
        <h3 style="color: white; text-align: center; margin-top: 20px;">晶圆智能检测系统</h3>

        <el-menu :default-active="activeIndex" @select="handleSelect" active-text-color="#409EFF" background-color="#304156" text-color="#bfcbd9" style="border-right: none;">
          <el-sub-menu index="1">
            <template #title>
              <el-icon><Monitor /></el-icon><span>检测管理</span>
            </template>
            <el-menu-item index="1-1">上传检测任务</el-menu-item>
            <el-menu-item index="1-2">历史检测记录</el-menu-item>
          </el-sub-menu>
          <el-menu-item index="2">
            <el-icon><DataLine /></el-icon><span>数据统计大屏</span>
          </el-menu-item>
        </el-menu>
      </el-aside>

      <el-container>
        <el-header style="background-color: #fff; border-bottom: 1px solid #dcdfe6; display: flex; align-items: center;">
          <strong style="font-size: 18px;">系统工作台</strong>
        </el-header>

        <el-main style="background-color: #f0f2f5;">

          <el-card v-if="activeIndex === '1-1'" class="box-card" style="min-height: 600px;">
            <el-tabs type="border-card">

              <el-tab-pane label="单图高精度检测">
                <div style="text-align: center; padding: 20px;">
                  <div style="margin-bottom: 20px;">
                    <el-input v-model="imgTaskName" placeholder="为本次检测任务命名..." style="width: 300px;">
                      <template #prepend>任务名称</template>
                    </el-input>
                  </div>

                  <input type="file" ref="fileInput" @change="onImgChange" accept="image/*" style="display: none;" />
                  <el-button type="primary" size="large" @click="triggerImgUpload">选择晶圆图片</el-button>
                  <p v-if="selectedFile" style="color: #606266; margin: 15px 0;">已选文件: {{ selectedFile.name }}</p>

                  <div style="margin-top: 20px;">
                    <el-button type="success" size="large" @click="submitImage" :loading="isImgLoading">开始检测</el-button>
                  </div>

                  <div v-if="imgResult.url" style="margin-top: 30px;">
                    <el-image :src="imgResult.url" style="max-width: 500px; border-radius: 8px;" :preview-src-list="[imgResult.url]"></el-image>
                    <el-card shadow="hover" style="margin-top: 20px; max-width: 500px; margin: 20px auto; text-align: left;">
                      <template #header><div style="font-weight: bold; font-size: 16px;">智能诊断报告</div></template>
                      <p><strong>发现缺陷：</strong><el-tag :type="imgResult.label === 'Normal' ? 'success' : 'danger'">{{ imgResult.label }}</el-tag></p>
                      <p><strong>风险等级：</strong><el-tag :type="imgResult.risk === 'High' ? 'danger' : 'warning'">{{ imgResult.risk || 'Low' }}</el-tag></p>
                      <p><strong>专家建议：</strong><span style="color: #606266;">{{ imgResult.advice }}</span></p>
                    </el-card>
                  </div>
                </div>
              </el-tab-pane>

              <el-tab-pane label="实时视频批量检测">
                <div style="text-align: center; padding: 20px;">
                  <div style="margin-bottom: 20px;">
                    <el-input v-model="vidTaskName" placeholder="为本次视频任务命名..." style="width: 300px;">
                      <template #prepend>任务名称</template>
                    </el-input>
                  </div>

                  <input type="file" ref="videoInput" @change="onVideoChange" accept="video/mp4,video/*" style="display: none" />
                  <el-button type="primary" size="large" @click="triggerVideoUpload">上传产线视频</el-button>
                  <p v-if="selectedVideo" style="color: #606266; margin: 15px 0;">已选文件: {{ selectedVideo.name }}</p>

                  <div style="margin-top: 20px;">
                    <el-button type="warning" size="large" @click="submitVideo" :loading="isVideoLoading">启动流式分析</el-button>
                  </div>

                  <div v-if="vidResult.url" style="margin-top: 30px;">
                    <video :src="vidResult.url" controls autoplay muted style="max-width: 600px; border-radius: 8px;"></video>
                    <el-card shadow="hover" style="margin-top: 20px; max-width: 600px; margin: 20px auto; text-align: left;">
                      <template #header><div style="font-weight: bold; font-size: 16px;">批次综合诊断报告</div></template>
                      <p><strong>累计发现缺陷类别：</strong><el-tag type="danger">{{ vidResult.label }}</el-tag></p>
                      <p><strong>批次最高风险：</strong><el-tag :type="vidResult.risk === 'High' ? 'danger' : 'warning'">{{ vidResult.risk }}</el-tag></p>
                      <p><strong>专家综合建议：</strong><span style="color: #606266;">{{ vidResult.advice }}</span></p>
                    </el-card>
                  </div>
                </div>
              </el-tab-pane>

            </el-tabs>
          </el-card>

          <el-card v-if="activeIndex === '1-2'" class="box-card">
            <template #header>
              <div style="display: flex; justify-content: space-between; align-items: center;">
                <span style="font-weight: bold;">全产线历史任务追溯</span>
                <el-input v-model="searchQuery" placeholder="输入任务名称或文件名..." style="width: 300px;" @keyup.enter="fetchHistory">
                  <template #append><el-button :icon="Search" @click="fetchHistory" /></template>
                </el-input>
              </div>
            </template>

            <el-table :data="historyList" stripe style="width: 100%" height="550">
              <el-table-column label="任务名称 / 原始文件" width="260">
                <template #default="scope">
                  <div style="font-weight: bold; color: #303133; font-size: 14px;">{{ scope.row.task_name }}</div>
                  <div style="font-size: 12px; color: #909399; margin-top: 4px;"><el-icon><Document /></el-icon> {{ scope.row.original_file_name }}</div>
                </template>
              </el-table-column>

              <el-table-column prop="detect_type" label="检测类型" width="90" align="center">
                <template #default="scope">
                  <el-tag :type="scope.row.detect_type === '视频' ? 'warning' : ''" effect="dark">{{ scope.row.detect_type }}</el-tag>
                </template>
              </el-table-column>

              <el-table-column label="状态" width="100" align="center">
                <template #default="scope">
                  <el-tag :type="scope.row.status === '成功' ? 'success' : 'danger'"><el-icon><Check /></el-icon> {{ scope.row.status }}</el-tag>
                </template>
              </el-table-column>

              <el-table-column label="检测结果" width="130" align="center">
                <template #default="scope">
                  <span v-if="scope.row.defect_count === 0" style="color: #67C23A; font-weight: bold;">正常 (无缺陷)</span>
                  <span v-else style="color: #F56C6C; font-weight: bold;">检出 {{ scope.row.defect_count }} 处缺陷</span>
                </template>
              </el-table-column>

              <el-table-column prop="created_at" label="创建时间" width="170" align="center" />

              <el-table-column label="操作" fixed="right" width="160" align="center">
                <template #default="scope">
                  <el-button type="primary" size="small" plain @click="openTaskDetail(scope.row)" style="margin-right: 8px;">查看</el-button>

                  <el-popconfirm
                    title="确认删除该任务及关联文件吗？"
                    confirm-button-text="删除"
                    cancel-button-text="取消"
                    confirm-button-type="danger"
                    @confirm="deleteRecord(scope.row.id)"
                  >
                    <template #reference>
                      <el-button type="danger" size="small" plain>删除</el-button>
                    </template>
                  </el-popconfirm>
                </template>
              </el-table-column>
            </el-table>
          </el-card>

          <el-card v-if="activeIndex === '2'" class="box-card">
            <template #header><div style="font-weight: bold;">产线数据监控中心</div></template>
            <h2 style="text-align: center;">系统累计处理任务: <span style="color: #409EFF; font-size: 36px;">{{ totalDetects }}</span> 次</h2>
            <el-row :gutter="20">
              <el-col :span="12"><div id="pie-chart" style="height: 400px;"></div></el-col>
              <el-col :span="12"><div id="line-chart" style="height: 400px;"></div></el-col>
            </el-row>
          </el-card>

          <el-dialog v-model="detailVisible" :title="'📑 任务档案：' + currentTask.task_name" width="75%">
            <el-descriptions title="基础作业信息" :column="3" border style="margin-bottom: 20px;">
              <el-descriptions-item label="任务类型"><el-tag :type="currentTask.detect_type === '视频' ? 'warning' : ''">{{ currentTask.detect_type }}</el-tag></el-descriptions-item>
              <el-descriptions-item label="原始文件名">{{ currentTask.original_file_name }}</el-descriptions-item>
              <el-descriptions-item label="文件大小">{{ currentTask.file_size }}</el-descriptions-item>
              <el-descriptions-item label="创建时间">{{ currentTask.created_at }}</el-descriptions-item>
              <el-descriptions-item label="检出缺陷数"><span style="color:#F56C6C;font-weight:bold;font-size:16px;">{{ currentTask.defect_count }} 处</span></el-descriptions-item>
              <el-descriptions-item label="模型平均置信度">{{ (currentTask.confidence * 100).toFixed(2) }}%</el-descriptions-item>
              <el-descriptions-item label="异常分类分布" :span="3"><el-tag type="danger" effect="plain">{{ currentTask.defect_label }}</el-tag></el-descriptions-item>
            </el-descriptions>

            <el-divider><el-icon><Monitor /></el-icon> 影像溯源对比</el-divider>

            <el-row :gutter="20">
              <el-col :span="12">
                <div style="text-align:center; font-weight:bold; margin-bottom:10px; color: #909399;">原始输入 (Input)</div>
                <div style="background-color: #f5f7fa; padding: 10px; border-radius: 8px; text-align: center;">
                  <el-image v-if="currentTask.detect_type === '图片'" :src="currentTask.orig_url" style="width:100%; border-radius:4px;" :preview-src-list="[currentTask.orig_url]" />
                  <video v-else :src="currentTask.orig_url" controls style="width:100%; border-radius:4px;"></video>
                </div>
              </el-col>
              <el-col :span="12">
                <div style="text-align:center; font-weight:bold; margin-bottom:10px; color: #409EFF;">AI 分析结果 (Output)</div>
                <div style="background-color: #ecf5ff; padding: 10px; border-radius: 8px; text-align: center;">
                  <el-image v-if="currentTask.detect_type === '图片'" :src="currentTask.res_url" style="width:100%; border-radius:4px;" :preview-src-list="[currentTask.res_url]" />
                  <video v-else :src="currentTask.res_url" controls style="width:100%; border-radius:4px;"></video>
                </div>
              </el-col>
            </el-row>

            <el-divider><el-icon><Document /></el-icon> 智能专家诊断结论</el-divider>
            <el-alert :title="'研判风险等级: ' + (currentTask.risk_level || '正常')" :type="currentTask.risk_level === 'High' ? 'error' : (currentTask.risk_level === 'Low' ? 'success' : 'warning')" :description="currentTask.advice" show-icon :closable="false" />

            <template #footer>
              <span class="dialog-footer">
                <el-button @click="detailVisible = false">关闭档案</el-button>
                <el-button type="success" @click="downloadReport(currentTask)">一键导出检测报告 (TXT)</el-button>
              </span>
            </template>
          </el-dialog>

        </el-main>
      </el-container>
    </el-container>
  </div>
</template>

<style>
body { margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif; }
.el-descriptions__label { width: 120px; font-weight: bold !important; color: #606266; }
</style>