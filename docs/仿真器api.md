# 仿真器api

来源：`仿真器api.html`

接口数量：47

## 接口目录

1. 执行IDC Step，并返回IDC需要的信息，包括参考线信息、位置信息、运动信息、感知信息、导航信息
2. 初始化新仿真器
3. 获取movement列表
4. 获取当前信号灯当前阶段信息
5. 获取流向对应信号灯灯色信息
6. 获取交通信号灯配时方案
7. 获取非机动车基础信息
8. 获取非机动车ID列表
9. 修改非机动车点位信息{x,y,z}, 航向角Phi
10. 获取交通参与者基本信息
11. 获取交通参与者移动信息
12. 获取交通参与者位置信息
13. 获取每一步生成的参与者id
14. 获取行人基础信息
15. 获取行人ID列表
16. 修改行人点位信息{x,y,z}, 航向角Phi
17. 重置仿真器
18. 执行仿真
19. 停止仿真器
20. 获取测试车辆ID列表
21. 获取车辆基本信息
22. 修改车辆基础信息, 暂不支持动力学相关参数
23. 检测车辆是否发生碰撞
24. 获取车辆控制参数信息
25. 修改车辆控制参数(方向盘转角、纵向加速度)
26. 修改车辆终点
27. 获取车辆距离参考线边界的距离
28. 设置车辆额外指标信息
29. 获取所有车辆ID列表
30. 获取导航信息
31. 修改车辆车道导航信息(暂不支持)
32. 修改车辆子路段导航信息
33. 设置车辆规划路径(带概率信息的)
34. 获取车辆运动信息
35. 修改车辆运动信息
36. 获取车辆导航信息
37. 设置车辆的障碍物感知信息
38. 获取车辆感知信息
39. 获取车辆规划路径
40. 修改车辆规划路径
41. 获取车辆位置信息
42. 修改车辆点位信息{x,y,z}, phi
43. 获取车辆可选参考线
44. 设置车辆的道路感知信息
45. 修改车辆路段导航信息(暂不支持)
46. 获取车辆传感器配置信息
47. 获取车辆目标速度

## 1. 执行IDC Step，并返回IDC需要的信息，包括参考线信息、位置信息、运动信息、感知信息、导航信息

- 方法：`POST`
- 路径：`/openapi/cosim/v2/simulation/idc_step`

### 请求头

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| x-md-rl-direct-addr | String | 是 | 仿真器地址，Init接口返回 |  |
| x-md-simulation_id | String | 是 | 仿真ID，Init接口返回 |  |
| authorization | String | 是 | bearer 授权信息 |  |

### 请求体参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| ref_limit | Float | 是 | 参考线长度限制, 单位:[m] |  |
| simulation_id | String | 是 | 仿真ID |  |
| ste_wheel | Float | 否 | 方向盘转角(如果为空则不生效), 单位:[rad] |  |
| vehicle_id | String | 是 | 车辆ID, 设置车辆控制信息, 以及返回车辆step执行后信息IdcStepRes |  |
| lon_acc | Float | 否 | 纵向加速度(如果为空则不生效), 单位:[m/s^2] |  |
| movement_id | String | 否 | 指定获取的movement_id的信号灯信息(如果为空则不返回数据) |  |

### 响应参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| perception_infos | []Object | 是 | 车辆感知信息 |  |
| base_info | Object | 是 | 感知对象的基础信息 |  |
| height | Float | 是 | 高, 单位: [m] |  |
| length | Float | 是 | 长, 单位: [m] |  |
| weight | Float | 是 | 重量, 单位: [kg] |  |
| width | Float | 是 | 宽, 单位: [m] |  |
| moving_info | Object | 是 | 感知对象的运动信息 |  |
| w | Float | 是 | 角速度, 单位:[m/s] |  |
| w_acc | Float | 是 | 角加速度, 单位:[m/s^2] |  |
| u | Float | 是 | 纵向速度, 单位:[m/s] |  |
| u_acc | Float | 是 | 纵向加速度, 单位:[m/s^2] |  |
| v | Float | 是 | 横向速度, 单位:[m/s] |  |
| v_acc | Float | 是 | 横向加速度, 单位:[m/s^2] |  |
| obj_id | String | 是 | 感知对象的ID |  |
| position | Object | 是 | 感知对象的位置信息 |  |
| link_id | String | 否 | link id |  |
| phi | Float | 否 | Depracated: 使用heading |  |
| junction_id | String | 否 | junction id |  |
| lane_index | Int | 是 | 车道编号 |  |
| lane_offset | Float | 是 | 车道偏移 |  |
| patch | Float | 否 | 俯仰角 |  |
| point | Object | 否 | 位置坐标 |  |
| x | Float | 是 | x轴坐标 |  |
| y | Float | 是 | y轴坐标 |  |
| z | Float | 是 | z轴坐标 |  |
| position_type | Int | 否 | 1 - 地图外 TODO 还有哪些选项 (弃用) |  |
| s | Float | 是 | s值 |  |
| t | Float | 是 | t值 |  |
| roll | Float | 否 | 横滚角 |  |
| type | Enum | 否 | Position_POSITION_TYPE_UNKNOWN:0，Position_POSITION_TYPE_IN_LANE:1，Position_POSITION_TYPE_IN_JUNCTION:2，Position_POSITION_TYPE_OUT_ROAD:3；类型(1:在车道内 \| 2:在路口内 \| 3:在道路外) |  |
| segment_id | String | 否 | segment id |  |
| dis_to_lane_end | Float | 否 | 距离车道终点的距离, 单位:[m] |  |
| heading | Float | 否 | 朝向 |  |
| lane_id | String | 否 | lane id |  |
| position | Object | 是 | 车辆位置信息 |  |
| phi | Float | 否 | Depracated: 使用heading |  |
| junction_id | String | 否 | junction id |  |
| lane_index | Int | 是 | 车道编号 |  |
| lane_offset | Float | 是 | 车道偏移 |  |
| patch | Float | 否 | 俯仰角 |  |
| point | Object | 否 | 位置坐标 |  |
| x | Float | 是 | x轴坐标 |  |
| y | Float | 是 | y轴坐标 |  |
| z | Float | 是 | z轴坐标 |  |
| position_type | Int | 否 | 1 - 地图外 TODO 还有哪些选项 (弃用) |  |
| s | Float | 是 | s值 |  |
| t | Float | 是 | t值 |  |
| roll | Float | 否 | 横滚角 |  |
| type | Enum | 否 | Position_POSITION_TYPE_UNKNOWN:0，Position_POSITION_TYPE_IN_LANE:1，Position_POSITION_TYPE_IN_JUNCTION:2，Position_POSITION_TYPE_OUT_ROAD:3；类型(1:在车道内 \| 2:在路口内 \| 3:在道路外) |  |
| segment_id | String | 否 | segment id |  |
| dis_to_lane_end | Float | 否 | 距离车道终点的距离, 单位:[m] |  |
| heading | Float | 否 | 朝向 |  |
| lane_id | String | 否 | lane id |  |
| link_id | String | 否 | link id |  |
| reference_lines | []Object | 是 | 车辆参考线信息 |  |
| lane_ids | []String | 是 | lane id 列表 |  |
| lane_idxes | []Int | 否 | Deprecated: 弃用 |  |
| lane_types | []String | 是 | 类型列表(其中包含:"lane"和"connection") |  |
| opposite | Bool | 是 | 是否逆行(true: 逆行 \| false: 顺行) |  |
| points | []Object | 是 | 坐标点集合 |  |
| x | Float | 是 | x轴坐标 |  |
| y | Float | 是 | y轴坐标 |  |
| z | Float | 是 | z轴坐标 |  |
| dis_to_link_boundary | Object | 是 | 主车到左右边界的距离 |  |
| left | Float | 是 | 与左边界距离, 单位: [m] |  |
| right | Float | 是 | 与右边界距离, 单位: [m] |  |
| movement_signal | Object | 是 | 流向对应信号灯灯色信息 |  |
| countdown | Int | 否 | 倒计时, 单位:[s] |  |
| current_signal | Int | 否 | 当前灯色(0:无信号灯或信号灯损坏 \| 1:红灯 \| 2:绿灯 \| 3:黄灯) |  |
| step_res | Object | 是 | 每一步执行的结果 |  |
| message | String | 否 | 执行结果的描述信息 |  |
| code | Int | 是 | 0:运行中 \| 1001:正常结束 \| 1002:未通过 |  |
| collision_status | Bool | 是 | 是否碰撞(true: 碰撞 \| false: 未碰撞) |  |
| idc_vehicle_nav | Object | 是 | IDC Vehicle Nav信息 |  |
| dis_to_next_junction | Float | 是 | 距离下一个路口距离, 路口内为0.0, 单位:[m] |  |
| link_junction_nav | []String | 是 | 子路段与路口拼接 |  |
| link_path_nav | []String | 是 | 子路段导航 |  |
| next_junction_id | String | 是 | 下一个路口 |  |
| next_movement_id | String | 是 | 下一个movement |  |
| moving_info | Object | 是 | 车辆运动信息 |  |
| u | Float | 是 | 纵向速度, 单位:[m/s] |  |
| u_acc | Float | 是 | 纵向加速度, 单位:[m/s^2] |  |
| v | Float | 是 | 横向速度, 单位:[m/s] |  |
| v_acc | Float | 是 | 横向加速度, 单位:[m/s^2] |  |
| w | Float | 是 | 角速度, 单位:[m/s] |  |
| w_acc | Float | 是 | 角加速度, 单位:[m/s^2] |  |
| navigation_info | Object | 是 | 车辆导航信息 |  |
| link_nav | []String | 是 | 子路段导航 |  |
| destination | Object | 是 | 终点位置 |  |
| lane_offset | Float | 是 | 车道偏移 |  |
| patch | Float | 否 | 俯仰角 |  |
| point | Object | 否 | 位置坐标 |  |
| z | Float | 是 | z轴坐标 |  |
| x | Float | 是 | x轴坐标 |  |
| y | Float | 是 | y轴坐标 |  |
| position_type | Int | 否 | 1 - 地图外 TODO 还有哪些选项 (弃用) |  |
| s | Float | 是 | s值 |  |
| t | Float | 是 | t值 |  |
| roll | Float | 否 | 横滚角 |  |
| type | Enum | 否 | Position_POSITION_TYPE_UNKNOWN:0，Position_POSITION_TYPE_IN_LANE:1，Position_POSITION_TYPE_IN_JUNCTION:2，Position_POSITION_TYPE_OUT_ROAD:3；类型(1:在车道内 \| 2:在路口内 \| 3:在道路外) |  |
| segment_id | String | 否 | segment id |  |
| dis_to_lane_end | Float | 否 | 距离车道终点的距离, 单位:[m] |  |
| heading | Float | 否 | 朝向 |  |
| lane_id | String | 否 | lane id |  |
| link_id | String | 否 | link id |  |
| phi | Float | 否 | Depracated: 使用heading |  |
| junction_id | String | 否 | junction id |  |
| lane_index | Int | 是 | 车道编号 |  |

## 2. 初始化新仿真器

- 方法：`POST`
- 路径：`/openapi/cosim/v2/simulation/init`

### 请求头

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| authorization | String | 是 | bearer 授权信息 |  |

### 请求体参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| scen_ver | String | 是 | 场景版本 |  |
| sim_record_id | String | 否 | 仿真记录ID |  |
| max_step | Int | 否 | 最大仿真步数 |  |
| record_id | String | 否 | 业务Id |  |
| scen_id | String | 是 | 场景ID |  |

### 响应参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| new_record_id | Int | 否 | 新仿真记录ID |  |
| simulation_addr | String | 是 | 仿真器地址 |  |
| simulation_id | String | 是 | 仿真ID |  |

## 3. 获取movement列表

- 方法：`POST`
- 路径：`/openapi/cosim/v2/simulation/map/movement/list/get`

### 请求头

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| x-md-rl-direct-addr | String | 是 | 仿真器地址，Init接口返回 |  |
| x-md-simulation_id | String | 是 | 仿真ID，Init接口返回 |  |
| authorization | String | 是 | bearer 授权信息 |  |

### 请求体参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| junction_id | String | 是 | junction id |  |
| simulation_id | String | 是 | 仿真ID |  |

### 响应参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| list | []Object | 是 | movement 列表 |  |
| junction_id | String | 是 | junction id |  |
| map_id | Int | 是 | 地图id |  |
| movement_id | String | 是 | movement id |  |
| upstream_link_id | String | 是 | 入路口link id |  |
| downstream_link_id | String | 是 | 出路口link id |  |
| flow_direction | String | 是 | 流向("straight":"直行" \| "left":"左转" \| "right":"右转" \| "turn":"掉头") |  |

## 4. 获取当前信号灯当前阶段信息

- 方法：`POST`
- 路径：`/openapi/cosim/v2/simulation/map/traffic_light/current_stage/get`

### 请求头

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| x-md-rl-direct-addr | String | 是 | 仿真器地址，Init接口返回 |  |
| x-md-simulation_id | String | 是 | 仿真ID，Init接口返回 |  |
| authorization | String | 是 | bearer 授权信息 |  |

### 请求体参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| junction_id | String | 是 | junction Id |  |
| simulation_id | String | 是 | 仿真ID |  |

### 响应参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| countdown | Int | 是 | 倒计时(s) |  |
| movement_ids | []String | 是 | 当前阶段包含的绿灯流向 |  |

## 5. 获取流向对应信号灯灯色信息

- 方法：`POST`
- 路径：`/openapi/cosim/v2/simulation/map/traffic_light/phase_info/get`

### 请求头

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| x-md-rl-direct-addr | String | 是 | 仿真器地址，Init接口返回 |  |
| x-md-simulation_id | String | 是 | 仿真ID，Init接口返回 |  |
| authorization | String | 是 | bearer 授权信息 |  |

### 请求体参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| movement_id | String | 是 | movement id (流向id) |  |
| simulation_id | String | 是 | 仿真ID |  |

### 响应参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| current_signal | Int | 否 | 当前灯色(0:无信号灯或信号灯损坏 \| 1:红灯 \| 2:绿灯 \| 3:黄灯) |  |
| countdown | Int | 否 | 倒计时, 单位:[s] |  |

## 6. 获取交通信号灯配时方案

- 方法：`POST`
- 路径：`/openapi/cosim/v2/simulation/map/traffic_light/signal_plan/get`

### 请求头

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| x-md-rl-direct-addr | String | 是 | 仿真器地址，Init接口返回 |  |
| x-md-simulation_id | String | 是 | 仿真ID，Init接口返回 |  |
| authorization | String | 是 | bearer 授权信息 |  |

### 请求体参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| junction_id | String | 是 | junction id |  |
| simulation_id | String | 是 | 仿真ID |  |

### 响应参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| cycle | Int | 是 | 信号灯周期, 单位:[s] |  |
| junction_id | String | 是 | junction id |  |
| offset | Int | 是 | 信号灯相位偏移, 单位:[s] |  |
| stages | []Object | 是 | 信号灯相位列表 |  |
| duration | Int | 是 | 时长, 单位:[s] |  |
| movement_ids | []String | 是 | movement id (流向id) |  |

## 7. 获取非机动车基础信息

- 方法：`POST`
- 路径：`/openapi/cosim/v2/simulation/nmv/base_info/get`

### 请求头

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| x-md-rl-direct-addr | String | 是 | 仿真器地址，Init接口返回 |  |
| x-md-simulation_id | String | 是 | 仿真ID，Init接口返回 |  |
| authorization | String | 是 | bearer 授权信息 |  |

### 请求体参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| nmv_id_list | []String | 是 | 非机动车ID列表 - 最多支持1000个ID |  |
| simulation_id | String | 是 | 仿真ID |  |

### 响应参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| base_info_dict | Map | 是 | 非机动车基础信息 |  |
| height | Float | 是 | 高, 单位: [m] |  |
| length | Float | 是 | 长, 单位: [m] |  |
| weight | Float | 是 | 重量, 单位: [kg] |  |
| width | Float | 是 | 宽, 单位: [m] |  |

## 8. 获取非机动车ID列表

- 方法：`POST`
- 路径：`/openapi/cosim/v2/simulation/nmv/id_list/get`

### 请求头

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| x-md-rl-direct-addr | String | 是 | 仿真器地址，Init接口返回 |  |
| x-md-simulation_id | String | 是 | 仿真ID，Init接口返回 |  |
| authorization | String | 是 | bearer 授权信息 |  |

### 请求体参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| simulation_id | String | 是 | 仿真ID |  |

### 响应参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| list | []String | 否 | 非机动车ID列表 |  |

## 9. 修改非机动车点位信息{x,y,z}, 航向角Phi

- 方法：`POST`
- 路径：`/openapi/cosim/v2/simulation/nmv/position/set`

### 请求头

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| x-md-rl-direct-addr | String | 是 | 仿真器地址，Init接口返回 |  |
| x-md-simulation_id | String | 是 | 仿真ID，Init接口返回 |  |
| authorization | String | 是 | bearer 授权信息 |  |

### 请求体参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| nmv_id | String | 是 | 非机动车ID |  |
| phi | Float | 否 | 航向角(如果为空则不生效), 单位: [rad(弧度)] |  |
| point | Object | 否 | 坐标{x,y,z}(如果为空则不生效) |  |
| z | Float | 是 | z轴坐标 |  |
| x | Float | 是 | x轴坐标 |  |
| y | Float | 是 | y轴坐标 |  |
| simulation_id | String | 是 | 仿真ID |  |

### 响应参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| 无 |  |  |  |  |

## 10. 获取交通参与者基本信息

- 方法：`POST`
- 路径：`/openapi/cosim/v2/simulation/participant/base_info/get`

### 请求头

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| x-md-rl-direct-addr | String | 是 | 仿真器地址，Init接口返回 |  |
| x-md-simulation_id | String | 是 | 仿真ID，Init接口返回 |  |
| authorization | String | 是 | bearer 授权信息 |  |

### 请求体参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| participant_id_list | []String | 是 | 参与者ID列表 - 最多支持1000个ID |  |
| simulation_id | String | 是 | 仿真ID |  |

### 响应参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| base_info_dict | Map | 是 | 参与者基础信息(key: 参与者id, value: 参与者基础信息) |  |
| weight | Float | 是 | 重量, 单位: [kg] |  |
| width | Float | 是 | 宽, 单位: [m] |  |
| height | Float | 是 | 高, 单位: [m] |  |
| length | Float | 是 | 长, 单位: [m] |  |

## 11. 获取交通参与者移动信息

- 方法：`POST`
- 路径：`/openapi/cosim/v2/simulation/participant/moving_info/get`

### 请求头

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| x-md-rl-direct-addr | String | 是 | 仿真器地址，Init接口返回 |  |
| x-md-simulation_id | String | 是 | 仿真ID，Init接口返回 |  |
| authorization | String | 是 | bearer 授权信息 |  |

### 请求体参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| participant_id_list | []String | 是 | 参与者ID列表 - 最多支持1000个ID |  |
| simulation_id | String | 是 | 仿真ID |  |

### 响应参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| moving_info_dict | Map | 是 | 参与者移动信息(key: 参与者id, value: 参与者移动信息) |  |
| u_acc | Float | 是 | 纵向加速度, 单位:[m/s^2] |  |
| v | Float | 是 | 横向速度, 单位:[m/s] |  |
| v_acc | Float | 是 | 横向加速度, 单位:[m/s^2] |  |
| w | Float | 是 | 角速度, 单位:[m/s] |  |
| w_acc | Float | 是 | 角加速度, 单位:[m/s^2] |  |
| u | Float | 是 | 纵向速度, 单位:[m/s] |  |

## 12. 获取交通参与者位置信息

- 方法：`POST`
- 路径：`/openapi/cosim/v2/simulation/participant/position/get`

### 请求头

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| x-md-rl-direct-addr | String | 是 | 仿真器地址，Init接口返回 |  |
| x-md-simulation_id | String | 是 | 仿真ID，Init接口返回 |  |
| authorization | String | 是 | bearer 授权信息 |  |

### 请求体参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| participant_id_list | []String | 是 | 参与者ID列表 - 最多支持1000个ID |  |
| simulation_id | String | 是 | 仿真ID |  |

### 响应参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| position_dict | Map | 是 | 参与者位置信息 |  |
| link_id | String | 否 | link id |  |
| phi | Float | 否 | Depracated: 使用heading |  |
| junction_id | String | 否 | junction id |  |
| lane_index | Int | 是 | 车道编号 |  |
| lane_offset | Float | 是 | 车道偏移 |  |
| patch | Float | 否 | 俯仰角 |  |
| point | Object | 否 | 位置坐标 |  |
| y | Float | 是 | y轴坐标 |  |
| z | Float | 是 | z轴坐标 |  |
| x | Float | 是 | x轴坐标 |  |
| position_type | Int | 否 | 1 - 地图外 TODO 还有哪些选项 (弃用) |  |
| s | Float | 是 | s值 |  |
| t | Float | 是 | t值 |  |
| roll | Float | 否 | 横滚角 |  |
| type | Enum | 否 | Position_POSITION_TYPE_UNKNOWN:0，Position_POSITION_TYPE_IN_LANE:1，Position_POSITION_TYPE_IN_JUNCTION:2，Position_POSITION_TYPE_OUT_ROAD:3；类型(1:在车道内 \| 2:在路口内 \| 3:在道路外) |  |
| segment_id | String | 否 | segment id |  |
| dis_to_lane_end | Float | 否 | 距离车道终点的距离, 单位:[m] |  |
| heading | Float | 否 | 朝向 |  |
| lane_id | String | 否 | lane id |  |

## 13. 获取每一步生成的参与者id

- 方法：`POST`
- 路径：`/openapi/cosim/v2/simulation/participant/step_spawn_ids/get`

### 请求头

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| x-md-rl-direct-addr | String | 是 | 仿真器地址，Init接口返回 |  |
| x-md-simulation_id | String | 是 | 仿真ID，Init接口返回 |  |
| authorization | String | 是 | bearer 授权信息 |  |

### 请求体参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| simulation_id | String | 是 | 仿真ID |  |

### 响应参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| id_list | []String | 否 | 每一步生成的参与者id列表 |  |

## 14. 获取行人基础信息

- 方法：`POST`
- 路径：`/openapi/cosim/v2/simulation/ped/base_info/get`

### 请求头

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| x-md-rl-direct-addr | String | 是 | 仿真器地址，Init接口返回 |  |
| x-md-simulation_id | String | 是 | 仿真ID，Init接口返回 |  |
| authorization | String | 是 | bearer 授权信息 |  |

### 请求体参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| ped_id_list | []String | 是 | 行人ID列表 - 最多支持1000个ID |  |
| simulation_id | String | 是 | 仿真ID |  |

### 响应参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| base_info_dict | Map | 是 | 行人基础信息(key: 行人id, value: 行人基础信息) |  |
| height | Float | 是 | 高, 单位: [m] |  |
| length | Float | 是 | 长, 单位: [m] |  |
| weight | Float | 是 | 重量, 单位: [kg] |  |
| width | Float | 是 | 宽, 单位: [m] |  |

## 15. 获取行人ID列表

- 方法：`POST`
- 路径：`/openapi/cosim/v2/simulation/ped/id_list/get`

### 请求头

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| x-md-rl-direct-addr | String | 是 | 仿真器地址，Init接口返回 |  |
| x-md-simulation_id | String | 是 | 仿真ID，Init接口返回 |  |
| authorization | String | 是 | bearer 授权信息 |  |

### 请求体参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| simulation_id | String | 是 | 仿真ID |  |

### 响应参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| list | []String | 否 | 行人ID列表 |  |

## 16. 修改行人点位信息{x,y,z}, 航向角Phi

- 方法：`POST`
- 路径：`/openapi/cosim/v2/simulation/ped/position/set`

### 请求头

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| x-md-rl-direct-addr | String | 是 | 仿真器地址，Init接口返回 |  |
| x-md-simulation_id | String | 是 | 仿真ID，Init接口返回 |  |
| authorization | String | 是 | bearer 授权信息 |  |

### 请求体参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| ped_id | String | 是 | 行人ID |  |
| phi | Float | 否 | 航向角(如果为空则不生效), 单位: [rad(弧度)] |  |
| point | Object | 否 | 坐标{x,y,z}(如果为空则不生效) |  |
| x | Float | 是 | x轴坐标 |  |
| y | Float | 是 | y轴坐标 |  |
| z | Float | 是 | z轴坐标 |  |
| simulation_id | String | 是 | 仿真ID |  |

### 响应参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| 无 |  |  |  |  |

## 17. 重置仿真器

- 方法：`POST`
- 路径：`/openapi/cosim/v2/simulation/reset`

### 请求头

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| x-md-rl-direct-addr | String | 是 | 仿真器地址，Init接口返回 |  |
| x-md-simulation_id | String | 是 | 仿真ID，Init接口返回 |  |
| authorization | String | 是 | bearer 授权信息 |  |

### 请求体参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| simulation_id | String | 是 | 仿真ID |  |
| reset_env_ptcs | Object | 否 | 设定交通参与者重置时的配置项, reset_traffic_flow=true时生效。 |  |
| vehicle_conf | Object | 否 | 环境车辆参数配置 |  |
| density | Float | 否 | 密度(范围:0~1) |  |
| max_target_speed | Float | 否 | 期望速度上限, 单位: [m/s] |  |
| min_target_speed | Float | 否 | 期望速度下限, 单位: [m/s] |  |
| size_ratio | []Float | 否 | 小型车、中型车、大型车的比例(举例: [0.3,0.3,0.4]参数意为30%的小型车、30%的中型车、40%的大型车) |  |
| skill_ratio | []Float | 否 | 生疏型、一般型、熟练型的比例(举例: [0.3,0.3,0.4]参数意为30%的生疏型、30%的一般型、40%的熟练型) |  |
| style_ratio | []Float | 否 | 保守型、适中型、激进型的比例(举例: [0.3,0.3,0.4]参数意为30%的保守型、30%的适中型、40%的激进型) |  |
| nmv_conf | Object | 否 | 非机动车参数配置 |  |
| max_target_speed | Float | 否 | 期望速度上限, 单位: [m/s] |  |
| min_target_speed | Float | 否 | 期望速度下限, 单位: [m/s] |  |
| style_ratio | []Float | 否 | 保守型、适中型、激进型的比例(举例: [0.3,0.3,0.4]参数意为30%的保守型、30%的适中型、40%的激进型) |  |
| subtype_ratio | []Float | 否 | 子类型的比例(举例: [0.3,0.7]参数意为30%的电动自行车,70%的三轮车) |  |
| density | Float | 否 | 密度(范围:0~1) |  |
| ped_conf | Object | 否 | 行人参数配置 |  |
| ages_ratio | []Float | 否 | 儿童、成人、老人的比例(举例: [0.3,0.3,0.4]参数意为30%的儿童、30%的成人、40%的老人) |  |
| density | Float | 否 | 密度(范围:0~1) |  |
| style_ratio | []Float | 否 | 保守型、适中型、激进型的比例(举例: [0.3,0.3,0.4]参数意为30%的保守型、30%的适中型、40%的激进型) |  |
| reset_traffic_flow | Bool | 是 | 是否重置交通流(true:重置;false:不重置) |  |
| reset_vehicle | []Object | 否 | 设定测试车辆重置时一些行为, reset_traffic_flow=true时生效。 |  |
| link_path | []String | 否 | 设置指定导航信息 |  |
| s_range | []Float | 否 | 基于link上的s,t坐标, 设置s范围。解释: 在link中的 [0.0, 100.0) 米内随机, 左闭右开。 |  |
| vehicle_id | String | 否 | 测试车辆ID |  |

### 响应参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| 无 |  |  |  |  |

## 18. 执行仿真

- 方法：`POST`
- 路径：`/openapi/cosim/v2/simulation/step`

### 请求头

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| x-md-rl-direct-addr | String | 是 | 仿真器地址，Init接口返回 |  |
| x-md-simulation_id | String | 是 | 仿真ID，Init接口返回 |  |
| authorization | String | 是 | bearer 授权信息 |  |

### 请求体参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| simulation_id | String | 是 | 仿真ID |  |

### 响应参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| message | String | 否 | 执行结果的描述信息 |  |
| code | Int | 是 | 0:运行中 \| 1001:正常结束 \| 1002:未通过 |  |

## 19. 停止仿真器

- 方法：`POST`
- 路径：`/openapi/cosim/v2/simulation/stop`

### 请求头

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| x-md-rl-direct-addr | String | 是 | 仿真器地址，Init接口返回 |  |
| x-md-simulation_id | String | 是 | 仿真ID，Init接口返回 |  |
| authorization | String | 是 | bearer 授权信息 |  |

### 请求体参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| simulation_id | String | 是 | 仿真ID |  |

### 响应参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| 无 |  |  |  |  |

## 20. 获取测试车辆ID列表

- 方法：`POST`
- 路径：`/openapi/cosim/v2/simulation/test_vehicle/id_list/get`

### 请求头

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| x-md-rl-direct-addr | String | 是 | 仿真器地址，Init接口返回 |  |
| x-md-simulation_id | String | 是 | 仿真ID，Init接口返回 |  |
| authorization | String | 是 | bearer 授权信息 |  |

### 请求体参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| simulation_id | String | 是 | 仿真ID |  |

### 响应参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| list | []String | 是 | 车辆ID列表 |  |

## 21. 获取车辆基本信息

- 方法：`POST`
- 路径：`/openapi/cosim/v2/simulation/vehicle/base_info/get`

### 请求头

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| x-md-rl-direct-addr | String | 是 | 仿真器地址，Init接口返回 |  |
| x-md-simulation_id | String | 是 | 仿真ID，Init接口返回 |  |
| authorization | String | 是 | bearer 授权信息 |  |

### 请求体参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| id_list | []String | 是 | 车辆ID列表 - 最多支持1000个ID |  |
| simulation_id | String | 是 | 仿真ID |  |

### 响应参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| info_dict | Map | 是 | 车辆ID与车辆基础信息映射表 |  |
| base_info | Object | 是 | 物体基础描述信息 |  |
| height | Float | 是 | 高, 单位: [m] |  |
| length | Float | 是 | 长, 单位: [m] |  |
| weight | Float | 是 | 重量, 单位: [kg] |  |
| width | Float | 是 | 宽, 单位: [m] |  |
| dynamic_info | Object | 是 | 动力学基础描述信息 |  |
| front_axle_to_center | Float | 否 | 前轴到重心距离, 单位: [m] |  |
| front_wheel_stiffness | Float | 否 | 前轮转弯刚度, 单位: [N/rad] |  |
| rear_axle_to_center | Float | 否 | 后轴到重心距离, 单位: [m] |  |
| rear_wheel_stiffness | Float | 否 | 后轮转弯刚度, 单位: [N/rad] |  |
| yaw_moment_of_inertia | Float | 否 | 重心处的极惯性矩, 单位: [kg*m^2] |  |

## 22. 修改车辆基础信息, 暂不支持动力学相关参数

- 方法：`POST`
- 路径：`/openapi/cosim/v2/simulation/vehicle/base_info/set`

### 请求头

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| x-md-rl-direct-addr | String | 是 | 仿真器地址，Init接口返回 |  |
| x-md-simulation_id | String | 是 | 仿真ID，Init接口返回 |  |
| authorization | String | 是 | bearer 授权信息 |  |

### 请求体参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| base_info | Object | 是 | 基础信息 |  |
| height | Float | 是 | 高, 单位: [m] |  |
| length | Float | 是 | 长, 单位: [m] |  |
| weight | Float | 是 | 重量, 单位: [kg] |  |
| width | Float | 是 | 宽, 单位: [m] |  |
| dynamic_info | Object | 否 | 动力学基础信息(暂不支持) |  |
| rear_axle_to_center | Float | 否 | 后轴到重心距离, 单位: [m] |  |
| rear_wheel_stiffness | Float | 否 | 后轮转弯刚度, 单位: [N/rad] |  |
| yaw_moment_of_inertia | Float | 否 | 重心处的极惯性矩, 单位: [kg*m^2] |  |
| front_axle_to_center | Float | 否 | 前轴到重心距离, 单位: [m] |  |
| front_wheel_stiffness | Float | 否 | 前轮转弯刚度, 单位: [N/rad] |  |
| simulation_id | String | 是 | 仿真ID |  |
| vehicle_id | String | 是 | 车辆ID |  |

### 响应参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| 无 |  |  |  |  |

## 23. 检测车辆是否发生碰撞

- 方法：`POST`
- 路径：`/openapi/cosim/v2/simulation/vehicle/collision/get`

### 请求头

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| x-md-rl-direct-addr | String | 是 | 仿真器地址，Init接口返回 |  |
| x-md-simulation_id | String | 是 | 仿真ID，Init接口返回 |  |
| authorization | String | 是 | bearer 授权信息 |  |

### 请求体参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| simulation_id | String | 是 | 仿真ID |  |
| vehicle_id | String | 是 | 车辆ID |  |

### 响应参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| collision_status | Bool | 是 | 碰撞状态(ture: 碰撞 \| false: 未碰撞) |  |

## 24. 获取车辆控制参数信息

- 方法：`POST`
- 路径：`/openapi/cosim/v2/simulation/vehicle/control/get`

### 请求头

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| x-md-rl-direct-addr | String | 是 | 仿真器地址，Init接口返回 |  |
| x-md-simulation_id | String | 是 | 仿真ID，Init接口返回 |  |
| authorization | String | 是 | bearer 授权信息 |  |

### 请求体参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| id_list | []String | 是 | 车辆ID列表 - 最多支持1000个ID |  |
| simulation_id | String | 是 | 仿真ID |  |

### 响应参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| control_info_dict | Map | 是 | 车辆ID与车辆控制参数映射表 |  |
| fl_torque | Float | 是 | 左前轮扭矩, 单位:[N*m] |  |
| fr_torque | Float | 是 | 右前轮扭矩, 单位:[N*m] |  |
| lon_acc | Float | 是 | 纵向加速度, 单位:[m/s^2] |  |
| rl_torque | Float | 是 | 左后轮扭矩, 单位:[N*m] |  |
| rr_torque | Float | 是 | 右后轮扭矩, 单位:[N*m] |  |
| ste_wheel | Float | 是 | 方向盘转角(逆时针为正) |  |

## 25. 修改车辆控制参数(方向盘转角、纵向加速度)

- 方法：`POST`
- 路径：`/openapi/cosim/v2/simulation/vehicle/control/set`

### 请求头

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| x-md-rl-direct-addr | String | 是 | 仿真器地址，Init接口返回 |  |
| x-md-simulation_id | String | 是 | 仿真ID，Init接口返回 |  |
| authorization | String | 是 | bearer 授权信息 |  |

### 请求体参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| lon_acc | Float | 否 | 纵向加速度(如果为空则不生效), 单位:[m/s^2] |  |
| simulation_id | String | 是 | 仿真ID |  |
| ste_wheel | Float | 否 | 前轮转角(如果为空则不生效), 单位:[rad(弧度)] |  |
| vehicle_id | String | 是 | 车辆ID |  |

### 响应参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| 无 |  |  |  |  |

## 26. 修改车辆终点

- 方法：`POST`
- 路径：`/openapi/cosim/v2/simulation/vehicle/destination/set`

### 请求头

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| x-md-rl-direct-addr | String | 是 | 仿真器地址，Init接口返回 |  |
| x-md-simulation_id | String | 是 | 仿真ID，Init接口返回 |  |
| authorization | String | 是 | bearer 授权信息 |  |

### 请求体参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| vehicle_id | String | 是 | 车辆ID |  |
| destination | Object | 是 | 终点位置信息 |  |
| z | Float | 是 | z轴坐标 |  |
| x | Float | 是 | x轴坐标 |  |
| y | Float | 是 | y轴坐标 |  |
| simulation_id | String | 是 | 仿真ID |  |

### 响应参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| 无 |  |  |  |  |

## 27. 获取车辆距离参考线边界的距离

- 方法：`POST`
- 路径：`/openapi/cosim/v2/simulation/vehicle/dis_to_link_boundary/get`

### 请求头

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| x-md-rl-direct-addr | String | 是 | 仿真器地址，Init接口返回 |  |
| x-md-simulation_id | String | 是 | 仿真ID，Init接口返回 |  |
| authorization | String | 是 | bearer 授权信息 |  |

### 请求体参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| simulation_id | String | 是 | 仿真ID |  |
| vehicle_id | String | 是 | 车辆ID |  |

### 响应参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| left | Float | 是 | 与左边界距离, 单位: [m] |  |
| right | Float | 是 | 与右边界距离, 单位: [m] |  |

## 28. 设置车辆额外指标信息

- 方法：`POST`
- 路径：`/openapi/cosim/v2/simulation/vehicle/extra_metrics/set`

### 请求头

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| x-md-rl-direct-addr | String | 是 | 仿真器地址，Init接口返回 |  |
| x-md-simulation_id | String | 是 | 仿真ID，Init接口返回 |  |
| authorization | String | 是 | bearer 授权信息 |  |

### 请求体参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| metrics | Map String | 是 | 实时指标, 例如: {"speed": "10.0", "acceleration": "2.0"} |  |
| simulation_id | String | 是 | 仿真ID |  |
| vehicle_id | String | 是 | 车辆ID |  |

### 响应参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| 无 |  |  |  |  |

## 29. 获取所有车辆ID列表

- 方法：`POST`
- 路径：`/openapi/cosim/v2/simulation/vehicle/id_list/get`

### 请求头

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| x-md-rl-direct-addr | String | 是 | 仿真器地址，Init接口返回 |  |
| x-md-simulation_id | String | 是 | 仿真ID，Init接口返回 |  |
| authorization | String | 是 | bearer 授权信息 |  |

### 请求体参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| simulation_id | String | 是 | 仿真ID |  |

### 响应参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| list | []String | 是 | 车辆ID列表 |  |

## 30. 获取导航信息

- 方法：`POST`
- 路径：`/openapi/cosim/v2/simulation/vehicle/idc_vehicle_nav/get`

### 请求头

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| x-md-rl-direct-addr | String | 是 | 仿真器地址，Init接口返回 |  |
| x-md-simulation_id | String | 是 | 仿真ID，Init接口返回 |  |
| authorization | String | 是 | bearer 授权信息 |  |

### 请求体参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| simulation_id | String | 是 | 仿真ID |  |
| vehicle_id | String | 是 | 车辆ID |  |

### 响应参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| dis_to_next_junction | Float | 是 | 距离下一个路口距离, 路口内为0.0, 单位:[m] |  |
| link_junction_nav | []String | 是 | 子路段与路口拼接 |  |
| link_path_nav | []String | 是 | 子路段导航 |  |
| next_junction_id | String | 是 | 下一个路口 |  |
| next_movement_id | String | 是 | 下一个movement |  |

## 31. 修改车辆车道导航信息(暂不支持)

- 方法：`POST`
- 路径：`/openapi/cosim/v2/simulation/vehicle/lane_nav/set`

### 请求头

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| x-md-rl-direct-addr | String | 是 | 仿真器地址，Init接口返回 |  |
| x-md-simulation_id | String | 是 | 仿真ID，Init接口返回 |  |
| authorization | String | 是 | bearer 授权信息 |  |

### 请求体参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| lane_nav | []Map String | 是 | 路段导航 |  |
| nav | Map String | 是 | 车道导航信息 |  |
| simulation_id | String | 是 | 仿真ID |  |
| vehicle_id | String | 是 | 车辆ID |  |

### 响应参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| 无 |  |  |  |  |

## 32. 修改车辆子路段导航信息

- 方法：`POST`
- 路径：`/openapi/cosim/v2/simulation/vehicle/link_nav/set`

### 请求头

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| x-md-rl-direct-addr | String | 是 | 仿真器地址，Init接口返回 |  |
| x-md-simulation_id | String | 是 | 仿真ID，Init接口返回 |  |
| authorization | String | 是 | bearer 授权信息 |  |

### 请求体参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| link_nav | []String | 是 | 子路段导航 |  |
| simulation_id | String | 是 | 仿真ID |  |
| vehicle_id | String | 是 | 车辆ID |  |

### 响应参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| 无 |  |  |  |  |

## 33. 设置车辆规划路径(带概率信息的)

- 方法：`POST`
- 路径：`/openapi/cosim/v2/simulation/vehicle/local_paths/set`

### 请求头

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| x-md-rl-direct-addr | String | 是 | 仿真器地址，Init接口返回 |  |
| x-md-simulation_id | String | 是 | 仿真ID，Init接口返回 |  |
| authorization | String | 是 | bearer 授权信息 |  |

### 请求体参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| choose_idx | Int | 否 | 选择的路径(不填即默认选择概率最高的) |  |
| local_paths | []Object | 是 | 本地路径 |  |
| points | []Object | 是 | 点位列表 |  |
| z | Float | 是 | z轴坐标 |  |
| x | Float | 是 | x轴坐标 |  |
| y | Float | 是 | y轴坐标 |  |
| prob | Float | 否 | 概率 |  |
| simulation_id | String | 是 | 仿真ID |  |
| vehicle_id | String | 是 | 车辆ID |  |

### 响应参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| 无 |  |  |  |  |

## 34. 获取车辆运动信息

- 方法：`POST`
- 路径：`/openapi/cosim/v2/simulation/vehicle/moving_info/get`

### 请求头

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| x-md-rl-direct-addr | String | 是 | 仿真器地址，Init接口返回 |  |
| x-md-simulation_id | String | 是 | 仿真ID，Init接口返回 |  |
| authorization | String | 是 | bearer 授权信息 |  |

### 请求体参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| id_list | []String | 是 | 车辆ID列表 - 最多支持1000个ID |  |
| simulation_id | String | 是 | 仿真ID |  |

### 响应参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| moving_info_dict | Map | 是 | 车辆ID与车辆移动信息映射表 |  |
| u | Float | 是 | 纵向速度, 单位:[m/s] |  |
| u_acc | Float | 是 | 纵向加速度, 单位:[m/s^2] |  |
| v | Float | 是 | 横向速度, 单位:[m/s] |  |
| v_acc | Float | 是 | 横向加速度, 单位:[m/s^2] |  |
| w | Float | 是 | 角速度, 单位:[m/s] |  |
| w_acc | Float | 是 | 角加速度, 单位:[m/s^2] |  |

## 35. 修改车辆运动信息

- 方法：`POST`
- 路径：`/openapi/cosim/v2/simulation/vehicle/moving_info/set`

### 请求头

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| x-md-rl-direct-addr | String | 是 | 仿真器地址，Init接口返回 |  |
| x-md-simulation_id | String | 是 | 仿真ID，Init接口返回 |  |
| authorization | String | 是 | bearer 授权信息 |  |

### 请求体参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| v_acc | Float | 否 | 横向加速度(如果为空则不生效), 单位:[m/s^2] |  |
| vehicle_id | String | 是 | 车辆ID |  |
| w | Float | 否 | 角速度(如果为空则不生效), 单位:[rad/s] |  |
| w_acc | Float | 否 | 角加速度(如果为空则不生效), 单位:[rad/s^2] |  |
| simulation_id | String | 是 | 仿真ID |  |
| u | Float | 否 | 纵向速度(如果为空则不生效), 单位:[m/s] |  |
| u_acc | Float | 否 | 纵向加速度(如果为空则不生效), 单位:[m/s^2] |  |
| v | Float | 否 | 横向速度(如果为空则不生效), 单位:[m/s] |  |

### 响应参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| 无 |  |  |  |  |

## 36. 获取车辆导航信息

- 方法：`POST`
- 路径：`/openapi/cosim/v2/simulation/vehicle/navigation/get`

### 请求头

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| x-md-rl-direct-addr | String | 是 | 仿真器地址，Init接口返回 |  |
| x-md-simulation_id | String | 是 | 仿真ID，Init接口返回 |  |
| authorization | String | 是 | bearer 授权信息 |  |

### 请求体参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| vehicle_id | String | 是 | 车辆ID |  |
| simulation_id | String | 是 | 仿真ID |  |

### 响应参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| navigation_info | Object | 是 | 导航信息(暂不支持route_nav以及lane_nav) |  |
| destination | Object | 是 | 终点位置 |  |
| junction_id | String | 否 | junction id |  |
| lane_index | Int | 是 | 车道编号 |  |
| lane_offset | Float | 是 | 车道偏移 |  |
| patch | Float | 否 | 俯仰角 |  |
| point | Object | 否 | 位置坐标 |  |
| x | Float | 是 | x轴坐标 |  |
| y | Float | 是 | y轴坐标 |  |
| z | Float | 是 | z轴坐标 |  |
| position_type | Int | 否 | 1 - 地图外 TODO 还有哪些选项 (弃用) |  |
| s | Float | 是 | s值 |  |
| t | Float | 是 | t值 |  |
| roll | Float | 否 | 横滚角 |  |
| type | Enum | 否 | Position_POSITION_TYPE_UNKNOWN:0，Position_POSITION_TYPE_IN_LANE:1，Position_POSITION_TYPE_IN_JUNCTION:2，Position_POSITION_TYPE_OUT_ROAD:3；类型(1:在车道内 \| 2:在路口内 \| 3:在道路外) |  |
| segment_id | String | 否 | segment id |  |
| dis_to_lane_end | Float | 否 | 距离车道终点的距离, 单位:[m] |  |
| heading | Float | 否 | 朝向 |  |
| lane_id | String | 否 | lane id |  |
| link_id | String | 否 | link id |  |
| phi | Float | 否 | Depracated: 使用heading |  |
| link_nav | []String | 是 | 子路段导航 |  |

## 37. 设置车辆的障碍物感知信息

- 方法：`POST`
- 路径：`/openapi/cosim/v2/simulation/vehicle/obstacle_perception/set`

### 请求头

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| x-md-rl-direct-addr | String | 是 | 仿真器地址，Init接口返回 |  |
| x-md-simulation_id | String | 是 | 仿真ID，Init接口返回 |  |
| authorization | String | 是 | bearer 授权信息 |  |

### 请求体参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| obstacles | []Object | 是 | 障碍物信息列表 |  |
| position | Object | 是 | 位置信息 |  |
| point | Object | 否 | 位置坐标 |  |
| x | Float | 是 | x轴坐标 |  |
| y | Float | 是 | y轴坐标 |  |
| z | Float | 是 | z轴坐标 |  |
| position_type | Int | 否 | 1 - 地图外 TODO 还有哪些选项 (弃用) |  |
| s | Float | 是 | s值 |  |
| t | Float | 是 | t值 |  |
| roll | Float | 否 | 横滚角 |  |
| type | Enum | 否 | Position_POSITION_TYPE_UNKNOWN:0，Position_POSITION_TYPE_IN_LANE:1，Position_POSITION_TYPE_IN_JUNCTION:2，Position_POSITION_TYPE_OUT_ROAD:3；类型(1:在车道内 \| 2:在路口内 \| 3:在道路外) |  |
| segment_id | String | 否 | segment id |  |
| dis_to_lane_end | Float | 否 | 距离车道终点的距离, 单位:[m] |  |
| heading | Float | 否 | 朝向 |  |
| lane_id | String | 否 | lane id |  |
| link_id | String | 否 | link id |  |
| phi | Float | 否 | Depracated: 使用heading |  |
| junction_id | String | 否 | junction id |  |
| lane_index | Int | 是 | 车道编号 |  |
| lane_offset | Float | 是 | 车道偏移 |  |
| patch | Float | 否 | 俯仰角 |  |
| type | Enum | 是 | Obstacle_TYPE_VEHICLE:0，Obstacle_TYPE_PEDESTRIAN:1，Obstacle_TYPE_NMV:2；障碍物类型(0: 机动车 \| 1: 行人 \| 2: 非机动车) |  |
| base_info | Object | 是 | 基础信息 |  |
| max_acc | Float | 否 | 最大加速度, 单位: [m/s²] |  |
| max_dec | Float | 否 | 最大减速度, 单位: [m/s²] |  |
| max_speed | Float | 否 | 最大速度, 单位: [m/s] |  |
| weight | Float | 否 | 重量, 单位: [kg] |  |
| width | Float | 是 | 宽, 单位: [m] |  |
| height | Float | 是 | 高, 单位: [m] |  |
| length | Float | 是 | 长, 单位: [m] |  |
| id | String | 是 | 障碍物id |  |
| moving_info | Object | 是 | 运动信息 |  |
| u_acc | Float | 是 | 纵向加速度, 单位:[m/s^2] |  |
| v | Float | 否 | 横向速度, 单位:[m/s] |  |
| v_acc | Float | 否 | 横向加速度, 单位:[m/s^2] |  |
| w | Float | 否 | 角速度, 单位:[m/s] |  |
| w_acc | Float | 否 | 角加速度, 单位:[m/s^2] |  |
| heading | Float | 是 | 行驶方向, 单位: [rad(弧度)] |  |
| u | Float | 是 | 纵向速度, 单位:[m/s] |  |
| simulation_id | String | 是 | 仿真ID |  |
| vehicle_id | String | 是 | 车辆ID |  |

### 响应参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| 无 |  |  |  |  |

## 38. 获取车辆感知信息

- 方法：`POST`
- 路径：`/openapi/cosim/v2/simulation/vehicle/perception/get`

### 请求头

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| x-md-rl-direct-addr | String | 是 | 仿真器地址，Init接口返回 |  |
| x-md-simulation_id | String | 是 | 仿真ID，Init接口返回 |  |
| authorization | String | 是 | bearer 授权信息 |  |

### 请求体参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| simulation_id | String | 是 | 仿真ID |  |
| vehicle_id | String | 是 | 车辆ID |  |

### 响应参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| list | []Object | 是 | 感知目标对象列表 |  |
| base_info | Object | 是 | 感知对象的基础信息 |  |
| weight | Float | 是 | 重量, 单位: [kg] |  |
| width | Float | 是 | 宽, 单位: [m] |  |
| height | Float | 是 | 高, 单位: [m] |  |
| length | Float | 是 | 长, 单位: [m] |  |
| moving_info | Object | 是 | 感知对象的运动信息 |  |
| v | Float | 是 | 横向速度, 单位:[m/s] |  |
| v_acc | Float | 是 | 横向加速度, 单位:[m/s^2] |  |
| w | Float | 是 | 角速度, 单位:[m/s] |  |
| w_acc | Float | 是 | 角加速度, 单位:[m/s^2] |  |
| u | Float | 是 | 纵向速度, 单位:[m/s] |  |
| u_acc | Float | 是 | 纵向加速度, 单位:[m/s^2] |  |
| obj_id | String | 是 | 感知对象的ID |  |
| position | Object | 是 | 感知对象的位置信息 |  |
| junction_id | String | 否 | junction id |  |
| lane_index | Int | 是 | 车道编号 |  |
| lane_offset | Float | 是 | 车道偏移 |  |
| patch | Float | 否 | 俯仰角 |  |
| point | Object | 否 | 位置坐标 |  |
| x | Float | 是 | x轴坐标 |  |
| y | Float | 是 | y轴坐标 |  |
| z | Float | 是 | z轴坐标 |  |
| position_type | Int | 否 | 1 - 地图外 TODO 还有哪些选项 (弃用) |  |
| s | Float | 是 | s值 |  |
| t | Float | 是 | t值 |  |
| roll | Float | 否 | 横滚角 |  |
| type | Enum | 否 | Position_POSITION_TYPE_UNKNOWN:0，Position_POSITION_TYPE_IN_LANE:1，Position_POSITION_TYPE_IN_JUNCTION:2，Position_POSITION_TYPE_OUT_ROAD:3；类型(1:在车道内 \| 2:在路口内 \| 3:在道路外) |  |
| segment_id | String | 否 | segment id |  |
| dis_to_lane_end | Float | 否 | 距离车道终点的距离, 单位:[m] |  |
| heading | Float | 否 | 朝向 |  |
| lane_id | String | 否 | lane id |  |
| link_id | String | 否 | link id |  |
| phi | Float | 否 | Depracated: 使用heading |  |

## 39. 获取车辆规划路径

- 方法：`POST`
- 路径：`/openapi/cosim/v2/simulation/vehicle/planning/get`

### 请求头

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| x-md-rl-direct-addr | String | 是 | 仿真器地址，Init接口返回 |  |
| x-md-simulation_id | String | 是 | 仿真ID，Init接口返回 |  |
| authorization | String | 是 | bearer 授权信息 |  |

### 请求体参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| simulation_id | String | 是 | 仿真ID |  |
| vehicle_id | String | 是 | 车辆ID |  |

### 响应参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| planning_path | []Object | 是 | 车辆的规划路径 |  |
| y | Float | 是 | y轴坐标 |  |
| z | Float | 是 | z轴坐标 |  |
| x | Float | 是 | x轴坐标 |  |

## 40. 修改车辆规划路径

- 方法：`POST`
- 路径：`/openapi/cosim/v2/simulation/vehicle/planning/set`

### 请求头

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| x-md-rl-direct-addr | String | 是 | 仿真器地址，Init接口返回 |  |
| x-md-simulation_id | String | 是 | 仿真ID，Init接口返回 |  |
| authorization | String | 是 | bearer 授权信息 |  |

### 请求体参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| simulation_id | String | 是 | 仿真ID |  |
| speed | []Float | 否 | 轨迹点速度, 单位:[m/s] |  |
| vehicle_id | String | 是 | 车辆ID |  |
| planning_path | []Object | 是 | 轨迹点 |  |
| x | Float | 是 | x轴坐标 |  |
| y | Float | 是 | y轴坐标 |  |
| z | Float | 是 | z轴坐标 |  |

### 响应参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| 无 |  |  |  |  |

## 41. 获取车辆位置信息

- 方法：`POST`
- 路径：`/openapi/cosim/v2/simulation/vehicle/position/get`

### 请求头

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| x-md-rl-direct-addr | String | 是 | 仿真器地址，Init接口返回 |  |
| x-md-simulation_id | String | 是 | 仿真ID，Init接口返回 |  |
| authorization | String | 是 | bearer 授权信息 |  |

### 请求体参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| id_list | []String | 是 | 车辆ID列表 - 最多支持1000个ID |  |
| simulation_id | String | 是 | 仿真ID |  |

### 响应参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| position_dict | Map | 是 | 车辆ID与车辆位置信息映射表 |  |
| segment_id | String | 否 | segment id |  |
| dis_to_lane_end | Float | 否 | 距离车道终点的距离, 单位:[m] |  |
| heading | Float | 否 | 朝向 |  |
| lane_id | String | 否 | lane id |  |
| link_id | String | 否 | link id |  |
| phi | Float | 否 | Depracated: 使用heading |  |
| junction_id | String | 否 | junction id |  |
| lane_index | Int | 是 | 车道编号 |  |
| lane_offset | Float | 是 | 车道偏移 |  |
| patch | Float | 否 | 俯仰角 |  |
| point | Object | 否 | 位置坐标 |  |
| y | Float | 是 | y轴坐标 |  |
| z | Float | 是 | z轴坐标 |  |
| x | Float | 是 | x轴坐标 |  |
| position_type | Int | 否 | 1 - 地图外 TODO 还有哪些选项 (弃用) |  |
| s | Float | 是 | s值 |  |
| t | Float | 是 | t值 |  |
| roll | Float | 否 | 横滚角 |  |
| type | Enum | 否 | Position_POSITION_TYPE_UNKNOWN:0，Position_POSITION_TYPE_IN_LANE:1，Position_POSITION_TYPE_IN_JUNCTION:2，Position_POSITION_TYPE_OUT_ROAD:3；类型(1:在车道内 \| 2:在路口内 \| 3:在道路外) |  |

## 42. 修改车辆点位信息{x,y,z}, phi

- 方法：`POST`
- 路径：`/openapi/cosim/v2/simulation/vehicle/position/set`

### 请求头

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| x-md-rl-direct-addr | String | 是 | 仿真器地址，Init接口返回 |  |
| x-md-simulation_id | String | 是 | 仿真ID，Init接口返回 |  |
| authorization | String | 是 | bearer 授权信息 |  |

### 请求体参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| phi | Float | 否 | 设置航向角(如果为空则不生效), 单位: [rad(弧度)] |  |
| point | Object | 否 | 设置{x,y,z}坐标(如果为空则不生效) |  |
| y | Float | 是 | y轴坐标 |  |
| z | Float | 是 | z轴坐标 |  |
| x | Float | 是 | x轴坐标 |  |
| simulation_id | String | 是 | 仿真ID |  |
| vehicle_id | String | 是 | 车辆ID |  |

### 响应参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| 无 |  |  |  |  |

## 43. 获取车辆可选参考线

- 方法：`POST`
- 路径：`/openapi/cosim/v2/simulation/vehicle/reference_line/get`

### 请求头

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| x-md-rl-direct-addr | String | 是 | 仿真器地址，Init接口返回 |  |
| x-md-simulation_id | String | 是 | 仿真ID，Init接口返回 |  |
| authorization | String | 是 | bearer 授权信息 |  |

### 请求体参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| limit | Float | 否 | 参考线长度限制(默认值为40m), 单位:[m] |  |
| simulation_id | String | 是 | 仿真ID |  |
| vehicle_id | String | 是 | 车辆ID |  |

### 响应参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| reference_lines | []Object | 是 | 参考线列表 |  |
| lane_ids | []String | 是 | lane id 列表 |  |
| lane_idxes | []Int | 否 | Deprecated: 弃用 |  |
| lane_types | []String | 是 | 类型列表(其中包含:"lane"和"connection") |  |
| opposite | Bool | 是 | 是否逆行(true: 逆行 \| false: 顺行) |  |
| points | []Object | 是 | 坐标点集合 |  |
| x | Float | 是 | x轴坐标 |  |
| y | Float | 是 | y轴坐标 |  |
| z | Float | 是 | z轴坐标 |  |

## 44. 设置车辆的道路感知信息

- 方法：`POST`
- 路径：`/openapi/cosim/v2/simulation/vehicle/road_perception/set`

### 请求头

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| x-md-rl-direct-addr | String | 是 | 仿真器地址，Init接口返回 |  |
| x-md-simulation_id | String | 是 | 仿真ID，Init接口返回 |  |
| authorization | String | 是 | bearer 授权信息 |  |

### 请求体参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| noa | Object | 是 | 感知地图信息 |  |
| junctions | []Object | 否 | 路口感知 |  |
| style | String | 否 | 线段类型("solid":"实线" \| "broken":"虚线" \| "marked":"散点标记") |  |
| color | String | 否 | 颜色("yellow":"黄色" \| "red":"红色" \| "green":"绿色" \| "blue":"蓝色" \| "purple":"紫色" \| "brown":"棕色") |  |
| points | []Object | 否 |  |  |
| y | Float | 是 | y轴坐标 |  |
| z | Float | 是 | z轴坐标 |  |
| x | Float | 是 | x轴坐标 |  |
| lane_boundaries | []Object | 否 | 车道边界线感知 |  |
| line | Object | 否 | 线段 |  |
| points | []Object | 否 |  |  |
| y | Float | 是 | y轴坐标 |  |
| z | Float | 是 | z轴坐标 |  |
| x | Float | 是 | x轴坐标 |  |
| style | String | 否 | 线段类型("solid":"实线" \| "broken":"虚线" \| "marked":"散点标记") |  |
| color | String | 否 | 颜色("yellow":"黄色" \| "red":"红色" \| "green":"绿色" \| "blue":"蓝色" \| "purple":"紫色" \| "brown":"棕色") |  |
| lane_center_lines | []Object | 否 | 感知车道中心线 |  |
| color | String | 否 | 颜色("yellow":"黄色" \| "red":"红色" \| "green":"绿色" \| "blue":"蓝色" \| "purple":"紫色" \| "brown":"棕色") |  |
| line | Object | 否 | 线段 |  |
| points | []Object | 否 |  |  |
| x | Float | 是 | x轴坐标 |  |
| y | Float | 是 | y轴坐标 |  |
| z | Float | 是 | z轴坐标 |  |
| style | String | 否 | 线段类型("solid":"实线" \| "broken":"虚线" \| "marked":"散点标记") |  |
| reference_lines | []Object | 否 | 参考线 |  |
| color | String | 否 | 颜色("yellow":"黄色" \| "red":"红色" \| "green":"绿色" \| "blue":"蓝色" \| "purple":"紫色" \| "brown":"棕色") |  |
| line | Object | 否 | 线段 |  |
| points | []Object | 否 |  |  |
| x | Float | 是 | x轴坐标 |  |
| y | Float | 是 | y轴坐标 |  |
| z | Float | 是 | z轴坐标 |  |
| style | String | 否 | 线段类型("solid":"实线" \| "broken":"虚线" \| "marked":"散点标记") |  |
| stop_lines | []Object | 否 | 停车线 |  |
| color | String | 否 | 颜色("yellow":"黄色" \| "red":"红色" \| "green":"绿色" \| "blue":"蓝色" \| "purple":"紫色" \| "brown":"棕色") |  |
| line | Object | 否 | 线段 |  |
| points | []Object | 否 |  |  |
| x | Float | 是 | x轴坐标 |  |
| y | Float | 是 | y轴坐标 |  |
| z | Float | 是 | z轴坐标 |  |
| style | String | 否 | 线段类型("solid":"实线" \| "broken":"虚线" \| "marked":"散点标记") |  |
| traffic_light_colors | Map Int | 否 | 红绿灯感知 <movement_id, TrafficLight> (0:无 \| 1:红 \| 2:黄 \| 3:绿) |  |
| virtual_polygons | []Object | 否 | 虚拟区域 |  |
| color | String | 否 | 颜色("yellow":"黄色" \| "red":"红色" \| "green":"绿色" \| "blue":"蓝色" \| "purple":"紫色" \| "brown":"棕色") |  |
| points | []Object | 否 |  |  |
| x | Float | 是 | x轴坐标 |  |
| y | Float | 是 | y轴坐标 |  |
| z | Float | 是 | z轴坐标 |  |
| style | String | 否 | 线段类型("solid":"实线" \| "broken":"虚线" \| "marked":"散点标记") |  |
| crosswalks | []Object | 否 | 人行横道感知 |  |
| color | String | 否 | 颜色("yellow":"黄色" \| "red":"红色" \| "green":"绿色" \| "blue":"蓝色" \| "purple":"紫色" \| "brown":"棕色") |  |
| points | []Object | 否 |  |  |
| x | Float | 是 | x轴坐标 |  |
| y | Float | 是 | y轴坐标 |  |
| z | Float | 是 | z轴坐标 |  |
| style | String | 否 | 线段类型("solid":"实线" \| "broken":"虚线" \| "marked":"散点标记") |  |
| simulation_id | String | 是 | 仿真ID |  |
| vehicle_id | String | 是 | 车辆ID |  |

### 响应参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| 无 |  |  |  |  |

## 45. 修改车辆路段导航信息(暂不支持)

- 方法：`POST`
- 路径：`/openapi/cosim/v2/simulation/vehicle/route_nav/set`

### 请求头

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| x-md-rl-direct-addr | String | 是 | 仿真器地址，Init接口返回 |  |
| x-md-simulation_id | String | 是 | 仿真ID，Init接口返回 |  |
| authorization | String | 是 | bearer 授权信息 |  |

### 请求体参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| simulation_id | String | 是 | 仿真ID |  |
| vehicle_id | String | 是 | 车辆ID |  |
| route_nav | []String | 是 | 路段导航 |  |

### 响应参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| 无 |  |  |  |  |

## 46. 获取车辆传感器配置信息

- 方法：`POST`
- 路径：`/openapi/cosim/v2/simulation/vehicle/sensor_config/get`

### 请求头

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| x-md-rl-direct-addr | String | 是 | 仿真器地址，Init接口返回 |  |
| x-md-simulation_id | String | 是 | 仿真ID，Init接口返回 |  |
| authorization | String | 是 | bearer 授权信息 |  |

### 请求体参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| simulation_id | String | 是 | 仿真ID |  |
| vehicle_id | String | 是 | 车辆ID |  |

### 响应参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| sensors_config | []Object | 是 | 传感器配置信息列表 |  |
| detect_range | Float | 是 | 检测范围距离(扇形半径), 单位: [m(米)] |  |
| install_lat | Float | 是 | 相对车辆质心横向偏移, 单位: [m(米)] |  |
| install_phi | Float | 是 | 安装位置与交通参与者朝向之间的夹角, 单位: [rad(弧度)] |  |
| install_y | Float | 是 | 相对车辆质心横向偏移, 单位: [m(米)] |  |
| sensor_id | String | 是 | 传感器id |  |
| sensor_type | Enum | 是 | SensorConfig_UNKNOWN:0，SensorConfig_CAMERA:1，SensorConfig_LIDAR:2，SensorConfig_RADAR:3；传感器类型(1: 摄像头 \| 2: 激光雷达 \| 3: 毫米波雷达) |  |
| detect_angle | Float | 是 | 检测范围角度(扇形圆心角), 单位: [rad(弧度)] |  |
| install_lon | Float | 是 | 相对车辆质心纵向偏移, 单位: [m(米)] |  |
| install_x | Float | 是 | 相对车辆质心纵向偏移, 单位: [m(米)] |  |
| sensor_error | Object | 是 | 传感器感知精度误差 |  |
| size_sigma | Float | 是 | 尺寸方差 |  |
| velocity_sigma | Float | 是 | 速度方差 |  |
| location_sigma | Float | 是 | 位置方差 |  |
| phi_sigma | Float | 是 | 朝向角方差 |  |

## 47. 获取车辆目标速度

- 方法：`POST`
- 路径：`/openapi/cosim/v2/simulation/vehicle/target_speed/get`

### 请求头

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| x-md-rl-direct-addr | String | 是 | 仿真器地址，Init接口返回 |  |
| x-md-simulation_id | String | 是 | 仿真ID，Init接口返回 |  |
| authorization | String | 是 | bearer 授权信息 |  |

### 请求体参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| simulation_id | String | 是 | 仿真ID |  |
| vehicle_id | String | 是 | 车辆ID |  |

### 响应参数

| 参数名 | 类型 | 必填 | 说明 | 默认值 |
| --- | --- | --- | --- | --- |
| target_speed | Float | 是 | 目标速度, 单位[m/s] |  |
