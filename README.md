# Satellite Earth

Home Assistant 自定义集成：拉取公开的地球静止卫星影像，提供 Camera 实体，并导出可用作 Lovelace 背景的透明图。

默认源：**Himawari-8 Full Disk ~2k**（亚太 / 中国视角）。也可在配置流程中选择 GOES-East / GOES-West 等。

影像来自公开气象卫星产品，**仅供展示与装饰，不可用于业务预报或应急决策**。本集成与 NOAA、JMA 及第三方桌面壁纸工具 **无官方隶属关系**。

仓库：https://github.com/liwei19920307/hass-satellite-earth

---

## 功能

| 项目 | 说明 |
|------|------|
| 集成域名 | `satellite_earth` |
| Camera | `camera.satellite_earth`（实体名以安装时选择的名称为准） |
| 本地目录 | `/config/www/satellite_earth/` → `/local/satellite_earth/` |
| 默认刷新 | 约每 20 分钟（可在集成选项中修改） |

### 无缓存图片 API（推荐在 Lovelace 中使用）

| API | 磁盘文件 | 用途 |
|-----|----------|------|
| `/api/satellite_earth/earth_clear.png` | `satellite_earth_clear.png` | **推荐背景**：透明外圈 |
| `/api/satellite_earth/earth.png` | `satellite_earth.png` | 方图透明版 |
| `/api/satellite_earth/earth.jpg` | `satellite_earth.jpg` | 原始卫星图（黑底） |
| `/api/satellite_earth/earth_wallpaper.jpg` | `satellite_earth_wallpaper.jpg` | 黑底 16:9 壁纸 |

文件仍会写入 `/local/satellite_earth/`，但该路径容易被浏览器缓存。**仪表盘背景 / 图片卡片请优先使用 `/api/satellite_earth/...`**。

---

## 安装

### HACS

1. HACS → 集成 → 右上角三点 → **Custom repositories**
2. Repository 填入：`https://github.com/liwei19920307/hass-satellite-earth`
3. Category 选择 **Integration**
4. 搜索并安装 **Satellite Earth**，然后重启 Home Assistant
5. **设置 → 设备与服务 → 添加集成 → Satellite Earth**

### 手动安装

1. 下载本仓库，将 `custom_components/satellite_earth/` 复制到 Home Assistant 的  
   `config/custom_components/satellite_earth/`
2. 重启 Home Assistant
3. **设置 → 设备与服务 → 添加集成 → Satellite Earth**

---

## 配置

配置流程中选择：

1. **卫星**（如 Himawari-8）
2. **视角**（如 Full Disk）
3. **分辨率**（仪表盘背景建议 ~2k；更大更清晰，也更耗流量与空间）

配置清单在线拉取失败时，会回退到内置的 Himawari-8 默认项。

**选项**（集成卡片 → 配置）：

- 刷新间隔（秒）
- 是否保存到 `/local/satellite_earth`

---

## Lovelace 背景示例

效果（`size: contain`，完整显示整颗地球）：

![Lovelace background example](custom_components/satellite_earth/docs/background_example.png)

```yaml
views:
  - type: sections
    title: Earth
    path: earth
    background:
      image: /api/satellite_earth/earth_clear.png
      opacity: 100
      size: contain
      alignment: center
      repeat: no-repeat
      attachment: fixed
    sections:
      - type: grid
        cards: []
```

使用原始 JPG（有黑底）：

```yaml
background:
  image: /api/satellite_earth/earth.jpg
  opacity: 100
  size: contain
  alignment: center
  repeat: no-repeat
  attachment: fixed
```

### `background` 字段取值

| 字段 | 示例 | 可选范围 | 说明 |
|------|------|----------|------|
| `image` | `/api/satellite_earth/earth_clear.png` | 任意图片 URL | 可选见上文 API 表 |
| `opacity` | `100` | `0`–`100`（默认 `100`） | `0` 全透，`100` 不透 |
| `size` | `contain` | `auto` / `cover` / `contain`（默认 `auto`） | 见下表 |
| `alignment` | `center` | 见下表（默认 `center`） | 背景在 view 内的位置 |
| `repeat` | `no-repeat` | `repeat` / `no-repeat`（默认 `no-repeat`） | 是否平铺 |
| `attachment` | `fixed` | `scroll` / `fixed`（默认 `scroll`） | 滚动时背景是否固定 |

#### `alignment`

`top left` · `top center` · `top right` · `center left` · `center` · `center right` · `bottom left` · `bottom center` · `bottom right`

#### `size`（地球图）

| 取值 | 效果 |
|------|------|
| `contain` | 整颗地球完整可见，可能留白（推荐） |
| `cover` | 铺满 view，可能裁切南北极 |
| `auto` | 原图像素尺寸，不一定铺满 |

官方说明：[Views — Background](https://www.home-assistant.io/dashboards/views/#background)

---

## Camera 卡片

```yaml
type: picture-entity
entity: camera.satellite_earth
camera_view: live
show_name: false
show_state: false
```

实体属性示例：`satellite`、`view`、`image_url`、`local_path`、`clear_path`、`api_paths`、`last_updated`。

---

## 更换卫星

1. **设置 → 设备与服务 → Satellite Earth**
2. 删除配置条目后重新添加，选择目标卫星 / 视角 / 分辨率
3. Lovelace 仍可使用同一 `/api/satellite_earth/...` 地址（后端文件会覆盖更新）

---

## 常见问题

**背景不更新**  
确认使用 `/api/satellite_earth/...`，不要用 `/local/satellite_earth/...`；必要时硬刷新浏览器 / App。

**显示黑边**  
背景用 `/api/satellite_earth/earth_clear.png`，不要用 `earth.jpg`。

**整球被裁切**  
使用 `size: contain`。

**下载失败 / 超时**  
部分地区访问 NOAA 源不稳定；Himawari 公开 CDN 通常更易用。集成会按刷新间隔重试，不会长时间卡死添加流程。容器内若有 `curl` 会优先使用。

**Invalid flow specified**  
关闭添加弹窗 → 强制刷新前端 → 再添加；并确认是否已存在可用配置条目。

---

## 许可与归属

- 代码采用 [MIT License](LICENSE)。
- 影像版权归对应气象卫星运营方（如 JMA / NOAA 等）所有。
