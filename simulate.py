import random
import matplotlib.pyplot as plt
import numpy as np
from collections import defaultdict

# 设置中文字体
plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

class MarketSimulator:
    def __init__(self):
        # 市场初始状态
        self.current_price = 3000  # 初始价格3000
        self.market_depth = []  # 挂单列表
        self.total_supply = 10000  # 商品总供应量
        self.available_supply = 200  # 市场流通量（缺货状态）
        
        # 价格拉升阶段
        self.price_stages = {
            'stage1': 10000,   # 第一阶段目标价
            'stage2': 30000,   # 第二阶段目标价
            'current_stage': 0  # 当前阶段
        }
        
        # 阶段转换点记录
        self.stage_transitions = []
        
        # 四类参与者 - 完整市场构成
        self.players = {
            'normal': 150,     # 150个普通人
            'pro': 15,         # 15个高玩
            'cheater_good': 5, # 3个善良作弊者
            'cheater_bad': 3,  # 3个恶意作弊者
            'me': 1            # 我
        }
        
        # 我的状态
        self.my_cash = 1000000  # 100万本金
        self.my_inventory = 100  # 100发存货
        
        # 做市商参数
        self.is_market_maker = True
        self.market_control = 1.0  # 市场控制度
        self.support_levels = []  # 支撑价位
        
        # 补货控制
        self.supply_events = []  # 记录所有补货事件
        
        # 参与者属性
        self.player_states = {}
        self._init_players()
        
        # 记录数据
        self.price_history = [self.current_price]
        self.supply_history = [self.available_supply]
        self.my_profit_history = [0]
        self.total_assets_history = [1000000]
        self.cheater_supply_history = [0]  # 每天补货总量
        self.stage_history = [0]
        self.market_depth_history = []  # 记录市场深度
        
        # 市场统计
        self.market_stats = {
            'total_trades': 0,
            'total_volume': 0,
            'price_volatility': [],
            'market_sentiment': []  # 市场情绪指数
        }
        
        # 善良作弊者补货条件
        self.cheater_trigger_price = 10000
        
    def _init_players(self):
        """初始化各类参与者"""
        # 普通人：有投机行为，构成市场基础
        for i in range(self.players['normal']):
            self.player_states[f"normal_{i}"] = {
                'type': 'normal',
                'cash': random.randint(20000, 100000),
                'inventory': random.randint(0, 5),
                'speculative_aggression': random.uniform(0.1, 0.8),  # 投机激进程度
                'trend_following': random.uniform(0.5, 0.9),  # 趋势跟随程度
                'panic_sell_threshold': random.uniform(0.7, 0.9),  # 恐慌抛售阈值
                'fomo_buy_threshold': random.uniform(1.1, 1.3),  # FOMO买入阈值
                'risk_tolerance': random.uniform(0.3, 0.7),  # 风险承受能力
                'recent_price_memory': [],  # 价格记忆
                'trade_count': 0,  # 交易次数
                'total_trade_value': 0  # 总交易额
            }
        
        # 高玩：大量资金，会大量采购，主要用于消耗
        for i in range(self.players['pro']):
            self.player_states[f"pro_{i}"] = {
                'type': 'pro',
                'cash': random.randint(500000, 3000000),  # 更多资金
                'inventory': random.randint(0, 10),
                'purchase_power': random.randint(100, 300),
                'aggressiveness': random.uniform(0.6, 0.9),
                'consumption_rate': random.uniform(0.05, 0.15),  # 消耗率
                'trigger_price': random.randint(8000, 15000),
                'trade_count': 0,
                'total_trade_value': 0
            }
        
        # 恶意作弊者：无限资金，恶意操纵市场
        for i in range(self.players['cheater_bad']):
            self.player_states[f"cheater_bad_{i}"] = {
                'type': 'cheater_bad',
                'cash': float('inf'),
                'inventory': 0,
                'purchase_power': random.randint(200, 500),
                'aggressiveness': random.uniform(0.8, 1.0),
                'manipulation_frequency': random.uniform(0.05, 0.1),  # 操纵频率
                'trade_count': 0,
                'total_trade_value': 0
            }
        
        # 善良作弊者：补货稳定市场
        for i in range(self.players['cheater_good']):
            self.player_states[f"cheater_good_{i}"] = {
                'type': 'cheater_good',
                'cash': 1000000,
                'inventory': 0,
                'supply_count': 0,
                'total_supplied': 0,
                'has_supplied': False,  # 标记是否已经补货
                'supply_trigger_price': random.randint(8000, 15000),  # 每个作弊者不同的触发价格
                'supply_cooldown': 0,  # 补货冷却时间
                'min_supply': 1000,    # 最小补货量
                'max_supply': 2000,    # 最大补货量
                'trade_count': 0,
                'total_trade_value': 0
            }
    
    def update_market_depth(self):
        """更新市场深度 - 只有我的卖单"""
        self.market_depth = []
        
        # 在做市阶段，我完全控制市场深度
        if self.is_market_maker:
            # 卖单（高于当前价）
            num_sell_orders = random.randint(3, 7)
            for i in range(num_sell_orders):
                price_increase = random.uniform(0.01, 0.1)  # 1%-10%溢价
                price = self.current_price * (1 + price_increase)
                quantity = random.randint(1, 5)
                
                self.market_depth.append({
                    'type': 'sell',
                    'price': price,
                    'quantity': quantity,
                    'player': 'me'
                })
            
            # 买单（低于当前价）- 用于应对抛售
            num_buy_orders = random.randint(2, 5)
            for i in range(num_buy_orders):
                price_decrease = random.uniform(0.02, 0.08)  # 2%-8%折价
                price = self.current_price * (1 - price_decrease)
                quantity = random.randint(2, 8)
                
                self.market_depth.append({
                    'type': 'buy',
                    'price': price,
                    'quantity': quantity,
                    'player': 'me'
                })
        
        # 记录市场深度
        self.market_depth_history.append({
            'price': self.current_price,
            'depth': self.market_depth.copy(),
            'timestamp': len(self.price_history)
        })
    
    def rapid_price_increase(self):
        """迅速拉升价格策略"""
        if self.price_stages['current_stage'] == 0 and self.current_price < self.price_stages['stage1']:
            # 第一阶段：3000->10000
            increase_rate = 0.15
            self.current_price *= (1 + increase_rate)
            
        elif self.price_stages['current_stage'] == 1 and self.current_price < self.price_stages['stage2']:
            # 第二阶段：10000->30000
            increase_rate = 0.12
            self.current_price *= (1 + increase_rate)
        
        # 检查阶段转换
        if self.current_price >= self.price_stages['stage1'] and self.price_stages['current_stage'] == 0:
            self.price_stages['current_stage'] = 1
            # 记录阶段转换点
            self.stage_transitions.append(len(self.price_history))
            print("🎯 达到第一阶段目标价10000，进入第二阶段")
        
        if self.current_price >= self.price_stages['stage2'] and self.price_stages['current_stage'] == 1:
            self.price_stages['current_stage'] = 2
            # 记录阶段转换点
            self.stage_transitions.append(len(self.price_history))
            print("🎯 价格拉升完成，进入做市阶段")
    
    def market_maker_strategy(self):
        """做市商策略 - 控制流动性成本"""
        if not self.is_market_maker or self.price_stages['current_stage'] < 2:
            return
        
        # 分析市场情绪和卖压
        sell_pressure = self.analyze_sell_pressure()
        buy_pressure = self.analyze_buy_pressure()
        
        # 如果有人试图低价抛售，小幅降价并大量收购
        if sell_pressure > buy_pressure * 1.5:
            print(f"📉 检测到卖压过大，小幅降价收购")
            # 降价3-5%
            price_decrease = random.uniform(0.03, 0.05)
            self.current_price *= (1 - price_decrease)
            
            # 大量收购抛售商品
            acquisition_qty = min(20, int(self.my_cash / self.current_price * 0.2))
            if acquisition_qty > 0 and self.available_supply > 0:
                actual_acquisition = min(acquisition_qty, self.available_supply)
                self.my_inventory += actual_acquisition
                self.my_cash -= actual_acquisition * self.current_price * 0.95  # 折价收购
                self.available_supply -= actual_acquisition
                print(f"💰 收购 {actual_acquisition} 个商品巩固垄断")
                
                # 设置支撑位
                self.support_levels.append(self.current_price)
                # 保留最近5个支撑位
                if len(self.support_levels) > 5:
                    self.support_levels.pop(0)
        
        # 正常情况下缓慢拉升价格
        elif self.available_supply < 300 and random.random() < 0.7:
            increase_rate = random.uniform(0.005, 0.015)  # 0.5%-1.5%缓慢上涨
            self.current_price *= (1 + increase_rate)
        
        # 更新市场深度
        self.update_market_depth()
    
    def individual_cheater_supply_actions(self, day):
        """多个善良作弊者的补货行为 - 每个都可以补货"""
        total_supply_today = 0
        
        # 检查每个善良作弊者是否满足补货条件
        for player_id, state in self.player_states.items():
            if state['type'] == 'cheater_good':
                # 检查冷却时间
                if state['supply_cooldown'] > 0:
                    state['supply_cooldown'] -= 1
                    continue
                
                # 检查是否已经补货过
                if state['has_supplied']:
                    continue
                
                # 检查触发条件：价格超过触发价，市场供应不足，不是模拟初期
                if (self.current_price >= state['supply_trigger_price'] and
                    self.available_supply < 500 and
                    day > 10 and  # 确保不是刚开始就补货
                    random.random() < 0.3):  # 30%概率触发补货
                    
                    # 确定补货数量 (1000-2000)
                    supply_quantity = random.randint(state['min_supply'], state['max_supply'])
                    # 补货价格略低于市场价
                    supply_price = self.current_price * random.uniform(0.7, 0.9)
                    
                    print(f"🎁 善良作弊者 {player_id} 补货 {supply_quantity} 个，价格 {supply_price:.0f}")
                    
                    # 执行补货
                    self.available_supply += supply_quantity
                    state['supply_count'] += 1
                    state['total_supplied'] += supply_quantity
                    state['has_supplied'] = True
                    state['supply_cooldown'] = random.randint(10, 20)  # 设置冷却时间
                    
                    # 记录补货事件
                    supply_event = {
                        'day': day,
                        'player': player_id,
                        'quantity': supply_quantity,
                        'price': supply_price,
                        'market_price': self.current_price
                    }
                    self.supply_events.append(supply_event)
                    
                    # 补货对价格的压制效应
                    price_decrease = random.uniform(0.1, 0.2)  # 10%-20%的价格下跌
                    self.current_price *= (1 - price_decrease)
                    print(f"📉 {player_id}补货导致价格下跌至: {self.current_price:.0f}")
                    
                    total_supply_today += supply_quantity
                    
                    # 一天内只允许一个作弊者补货，避免过度影响
                    break
        
        return total_supply_today
    
    def normal_player_actions(self, day):
        """普通人的市场行为 - 构成市场基础"""
        trades_today = 0
        
        for player_id, state in self.player_states.items():
            if state['type'] != 'normal':
                continue
                
            # 更新价格记忆
            if 'recent_price_memory' not in state:
                state['recent_price_memory'] = []
            state['recent_price_memory'].append(self.current_price)
            if len(state['recent_price_memory']) > 5:
                state['recent_price_memory'].pop(0)
            
            # 计算价格趋势
            if len(state['recent_price_memory']) >= 3:
                price_trend = (state['recent_price_memory'][-1] - state['recent_price_memory'][0]) / state['recent_price_memory'][0]
            else:
                price_trend = 0
            
            # 决定行为
            action = self.determine_normal_action(player_id, state, price_trend, day)
            
            if action['action'] != 'hold':
                self.execute_trade(player_id, action)
                trades_today += 1
                
                # 更新交易统计
                state['trade_count'] += 1
                quantity = action.get('quantity', 1)
                price = action.get('price', self.current_price)
                state['total_trade_value'] += quantity * price
                
                if 'reason' in action and random.random() < 0.1:  # 10%概率打印交易
                    print(f"👤 {player_id} {action['reason']}")
        
        return trades_today
    
    def determine_normal_action(self, player_id, state, price_trend, day):
        """决定普通人的行为"""
        action_decision = random.random()
        
        # 趋势跟随行为
        if price_trend > 0.05 and action_decision < state['trend_following'] * 0.3:
            # 上涨趋势，FOMO买入
            if state['cash'] > self.current_price:
                quantity = min(1, int(state['cash'] / self.current_price * 0.1))  # 谨慎买入
                return {'action': 'buy', 'quantity': quantity, 'counterparty': 'me', 'reason': 'FOMO买入'}
        
        elif price_trend < -0.03 and action_decision < state['speculative_aggression'] * 0.4:
            # 下跌趋势，恐慌抛售
            if state['inventory'] > 0:
                quantity = min(1, state['inventory'])
                # 尝试低价抛售
                sell_price = self.current_price * random.uniform(0.9, 0.98)
                return {'action': 'sell', 'quantity': quantity, 'price': sell_price, 'counterparty': 'me', 'reason': '恐慌抛售'}
        
        # 价格区间交易（支撑阻力位交易）
        if len(self.price_history) > 10:
            recent_high = max(self.price_history[-10:])
            recent_low = min(self.price_history[-10:])
            
            # 接近近期高点，可能卖出
            if self.current_price > recent_high * 0.95 and state['inventory'] > 0:
                if random.random() < 0.2:  # 20%概率卖出
                    quantity = min(1, state['inventory'])
                    return {'action': 'sell', 'quantity': quantity, 'counterparty': 'me', 'reason': '阻力位卖出'}
            
            # 接近近期低点，可能买入
            elif self.current_price < recent_low * 1.05 and state['cash'] > self.current_price:
                if random.random() < 0.2:  # 20%概率买入
                    quantity = 1
                    return {'action': 'buy', 'quantity': quantity, 'counterparty': 'me', 'reason': '支撑位买入'}
        
        # 正常买卖行为（基于个人风险偏好）
        if action_decision < state['risk_tolerance'] * 0.1:  # 风险承受能力影响交易频率
            if random.random() < 0.6:  # 60%概率买入
                if state['cash'] > self.current_price:
                    quantity = 1
                    return {'action': 'buy', 'quantity': quantity, 'counterparty': 'me', 'reason': '正常买入'}
            else:  # 40%概率卖出
                if state['inventory'] > 0:
                    quantity = 1
                    return {'action': 'sell', 'quantity': quantity, 'counterparty': 'me', 'reason': '正常卖出'}
        
        return {'action': 'hold'}
    
    def pro_player_actions(self, day):
        """高玩行为 - 大量采购和消耗"""
        trades_today = 0
        
        for player_id, state in self.player_states.items():
            if state['type'] != 'pro':
                continue
                
            # 消耗行为（按消耗率）
            if random.random() < state.get('consumption_rate', 0.1) and state['inventory'] > 0:
                # 消耗库存
                consumption_qty = min(1, state['inventory'])
                state['inventory'] -= consumption_qty
                # 消耗不影响市场价格
                continue
            
            # 采购行为（价格触发或策略性买入）
            if (self.current_price >= state.get('trigger_price', 0) or 
                (self.current_price < 5000 and random.random() < 0.3)):  # 低价时也可能买入
            
                if random.random() < state['aggressiveness']:
                    # 计算采购量
                    max_purchase = min(state['purchase_power'], 
                                     int(state['cash'] / self.current_price),
                                     self.available_supply)
                    
                    if max_purchase > 5:  # 只进行大量采购
                        purchase_qty = random.randint(int(max_purchase * 0.3), max_purchase)
                        if purchase_qty > 0 and self.execute_purchase(player_id, purchase_qty):
                            trades_today += 1
                            state['trade_count'] += 1
                            state['total_trade_value'] += purchase_qty * self.current_price
                            print(f"🎯 高玩 {player_id} 采购 {purchase_qty} 个")
        
        return trades_today
    
    def malicious_cheater_actions(self, day):
        """恶意作弊者行为 - 市场操纵"""
        trades_today = 0
        
        for player_id, state in self.player_states.items():
            if state['type'] != 'cheater_bad':
                continue
                
            # 随机操纵市场
            if random.random() < state['manipulation_frequency']:
                # 选择操纵方式：拉盘或砸盘
                if random.random() < 0.7:  # 70%概率拉盘
                    # 大量买入推高价格
                    purchase_qty = random.randint(50, 200)
                    if self.execute_purchase(player_id, purchase_qty):
                        trades_today += 1
                        state['trade_count'] += 1
                        print(f"🔥 恶意作弊者 {player_id} 拉盘买入 {purchase_qty} 个")
                
                else:  # 30%概率砸盘
                    # 如果有库存，大量卖出打压价格
                    if state['inventory'] > 0:
                        sell_qty = random.randint(10, min(50, state['inventory']))
                        # 低价抛售
                        sell_price = self.current_price * random.uniform(0.8, 0.9)
                        action = {'action': 'sell', 'quantity': sell_qty, 'price': sell_price, 'counterparty': 'me'}
                        self.execute_trade(player_id, action)
                        trades_today += 1
                        state['trade_count'] += 1
                        print(f"💥 恶意作弊者 {player_id} 砸盘卖出 {sell_qty} 个")
        
        return trades_today
    
    def compete_for_supply(self, supply_quantity, supply_price):
        """竞争购买补货商品"""
        available_quantity = supply_quantity
        buyers = []
        
        # 我优先收购
        my_max_buy = min(available_quantity, 500)  # 我最多买500个
        if my_max_buy > 0:
            my_buy = random.randint(int(my_max_buy * 0.7), my_max_buy)
            self.my_inventory += my_buy
            self.my_cash -= my_buy * supply_price
            available_quantity -= my_buy
            buyers.append(('me', my_buy))
            print(f"💰 我抢购 {my_buy} 个低价货")
        
        # 高玩收购
        pro_players = [pid for pid, state in self.player_states.items() 
                      if state['type'] == 'pro' and state['cash'] > supply_price]
        random.shuffle(pro_players)  # 随机顺序
        
        for player_id in pro_players[:5]:  # 随机5个高玩有机会购买
            if available_quantity <= 0:
                break
                
            state = self.player_states[player_id]
            max_buy = min(available_quantity, int(state['cash'] / supply_price), 100)
            if max_buy > 0:
                buy_quantity = random.randint(int(max_buy * 0.3), max_buy)
                state['cash'] -= buy_quantity * supply_price
                state['inventory'] += buy_quantity
                available_quantity -= buy_quantity
                buyers.append((player_id, buy_quantity))
        
        # 普通人收购
        normal_players = [pid for pid, state in self.player_states.items() 
                         if state['type'] == 'normal' and state['cash'] > supply_price]
        random.shuffle(normal_players)
        
        for player_id in normal_players[:20]:  # 随机20个普通人有购买机会
            if available_quantity <= 0:
                break
                
            state = self.player_states[player_id]
            if random.random() < 0.4:  # 40%概率购买
                max_buy = min(available_quantity, int(state['cash'] / supply_price), 3)  # 最多买3个
                if max_buy > 0:
                    buy_quantity = random.randint(1, max_buy)
                    state['cash'] -= buy_quantity * supply_price
                    state['inventory'] += buy_quantity
                    available_quantity -= buy_quantity
                    buyers.append((player_id, buy_quantity))
        
        # 剩余的商品进入市场流通
        self.available_supply += available_quantity
        
        print(f"📊 补货竞争结果: 总补货{supply_quantity}个，售出{supply_quantity - available_quantity}个")
        return buyers, available_quantity
    
    def execute_purchase(self, player_id, quantity):
        """执行采购"""
        if quantity <= 0 or self.available_supply < quantity:
            return False
            
        state = self.player_states[player_id]
        total_cost = quantity * self.current_price
        
        if state['cash'] < total_cost and state['type'] != 'cheater_bad':
            return False
        
        if state['type'] != 'cheater_bad':
            state['cash'] -= total_cost
        state['inventory'] += quantity
        
        self.my_cash += total_cost
        self.my_inventory = max(0, self.my_inventory - quantity)
        self.available_supply = max(0, self.available_supply - quantity)
        
        if quantity > 20:
            price_increase = min(0.1, quantity / 1000)
            self.current_price *= (1 + price_increase)
        
        return True
    
    def execute_trade(self, player_id, action):
        """执行交易"""
        if action['action'] in ['buy', 'sell'] and action.get('counterparty') == 'me':
            quantity = action.get('quantity', 1)
            price = action.get('price', self.current_price)
            
            player_state = self.player_states[player_id]
            
            if action['action'] == 'buy':
                if (player_state['cash'] >= price * quantity and 
                    self.my_inventory >= quantity and self.available_supply >= quantity):
                    player_state['cash'] -= price * quantity
                    player_state['inventory'] += quantity
                    self.my_cash += price * quantity
                    self.my_inventory -= quantity
                    self.available_supply -= quantity
                    
                    # 更新市场统计
                    self.market_stats['total_trades'] += 1
                    self.market_stats['total_volume'] += quantity * price
            
            elif action['action'] == 'sell':
                if (player_state['inventory'] >= quantity and 
                    self.my_cash >= price * quantity):
                    player_state['cash'] += price * quantity
                    player_state['inventory'] -= quantity
                    self.my_cash -= price * quantity
                    self.my_inventory += quantity
                    self.available_supply += quantity
                    
                    # 更新市场统计
                    self.market_stats['total_trades'] += 1
                    self.market_stats['total_volume'] += quantity * price
    
    def analyze_sell_pressure(self):
        """分析卖压"""
        pressure = 0
        for player_id, state in self.player_states.items():
            if state['type'] in ['normal', 'pro'] and state['inventory'] > 0:
                # 基于价格趋势计算卖压
                if len(state.get('recent_price_memory', [])) >= 2:
                    recent_trend = (state['recent_price_memory'][-1] - state['recent_price_memory'][-2]) / state['recent_price_memory'][-2]
                    if recent_trend < -0.02:  # 价格下跌时卖压增加
                        pressure += state['inventory'] * (1 - recent_trend)  # 下跌越多，卖压越大
                pressure += state['inventory'] * 0.1
        return pressure
    
    def analyze_buy_pressure(self):
        """分析买压"""
        pressure = 0
        for player_id, state in self.player_states.items():
            if state['type'] in ['normal', 'pro']:
                # 基于价格趋势计算买压
                if len(state.get('recent_price_memory', [])) >= 2:
                    recent_trend = (state['recent_price_memory'][-1] - state['recent_price_memory'][-2]) / state['recent_price_memory'][-2]
                    if recent_trend > 0.02:  # 价格上涨时买压增加
                        pressure += (state['cash'] / self.current_price) * (1 + recent_trend)
                pressure += (state['cash'] / self.current_price) * 0.1
        return pressure
    
    def calculate_market_sentiment(self):
        """计算市场情绪指数"""
        if len(self.price_history) < 2:
            return 0.5  # 中性
        
        # 基于价格变化计算情绪
        price_change = (self.price_history[-1] - self.price_history[-2]) / self.price_history[-2]
        
        # 基于交易量计算情绪
        volume_trend = 1.0  # 简化处理
        
        # 综合情绪指数 (0-1, 0.5为中性)
        sentiment = 0.5 + price_change * 10 + (volume_trend - 1) * 0.1
        return max(0, min(1, sentiment))  # 限制在0-1范围内
    
    def run_simulation(self, days=150):
        """运行模拟"""
        for day in range(days):
            print(f"\n=== 第{day+1}天 ===")
            print(f"价格: {self.current_price:.0f}, 供应: {self.available_supply}, 阶段: {self.price_stages['current_stage']}")
            
            # 价格拉升或做市策略
            if self.price_stages['current_stage'] < 2:
                self.rapid_price_increase()
            else:
                self.market_maker_strategy()
            
            # 多个善良作弊者补货行为
            total_supply_today = self.individual_cheater_supply_actions(day)
            self.cheater_supply_history.append(total_supply_today)
            
            # 如果有补货，进行竞争购买
            if total_supply_today > 0:
                # 使用平均补货价格
                avg_supply_price = self.current_price * 0.8  # 简化处理
                buyers, remaining = self.compete_for_supply(total_supply_today, avg_supply_price)
            
            # 恶意作弊者行动
            malicious_trades = self.malicious_cheater_actions(day)
            
            # 高玩行动
            pro_trades = self.pro_player_actions(day)
            
            # 普通人行动
            normal_trades = self.normal_player_actions(day)
            
            # 随机供应变化
            if random.random() < 0.6:
                supply_change = -random.randint(5, 20)
            else:
                supply_change = random.randint(10, 40)
            
            self.available_supply = max(0, min(2000, self.available_supply + supply_change))
            
            # 记录数据
            self.price_history.append(self.current_price)
            self.supply_history.append(self.available_supply)
            self.stage_history.append(self.price_stages['current_stage'])
            
            # 计算价格波动率
            if len(self.price_history) > 1:
                volatility = abs((self.price_history[-1] - self.price_history[-2]) / self.price_history[-2])
                self.market_stats['price_volatility'].append(volatility)
            
            # 计算市场情绪
            sentiment = self.calculate_market_sentiment()
            self.market_stats['market_sentiment'].append(sentiment)
            
            total_assets = self.my_cash + self.my_inventory * self.current_price
            self.total_assets_history.append(total_assets)
            self.my_profit_history.append(total_assets - 1000000)
    
    def plot_results(self):
        """绘制完整市场结果"""
        fig, axes = plt.subplots(2, 3, figsize=(18, 12))
        ax1, ax2, ax3, ax4, ax5, ax6 = axes.flatten()
        
        # 价格走势图
        ax1.plot(self.price_history, 'b-', linewidth=2, label='价格走势', alpha=0.8)
        
        # 标记阶段转换点
        for i, transition_day in enumerate(self.stage_transitions):
            if transition_day < len(self.price_history):
                ax1.plot(transition_day, self.price_history[transition_day], 'ro', 
                        markersize=10, label='阶段转换' if i == 0 else "")
        
        # 标记补货时刻
        for i, event in enumerate(self.supply_events):
            day = event['day']
            if day < len(self.price_history):
                ax1.plot(day, event['market_price'], 'go', 
                        markersize=8, label='补货事件' if i == 0 else "")
        
        ax1.axhline(y=10000, color='orange', linestyle='--', alpha=0.7, label='第一阶段目标')
        ax1.axhline(y=30000, color='red', linestyle='--', alpha=0.7, label='最终目标')
        ax1.set_ylabel('价格')
        ax1.set_xlabel('时间（天）')
        ax1.set_title('价格走势与关键事件')
        ax1.legend()
        ax1.grid(True, alpha=0.3)
        
        # 供应量变化
        ax2.plot(self.supply_history, 'g-', linewidth=2, label='市场供应量')
        ax2.set_ylabel('市场供应量')
        ax2.set_xlabel('时间（天）')
        ax2.set_title('市场供应变化')
        ax2.grid(True, alpha=0.3)
        
        # 我的资产变化
        ax3.plot(self.my_profit_history, 'r-', linewidth=2, label='净利润')
        ax3.plot(self.total_assets_history, 'b-', linewidth=2, label='总资产')
        ax3.axhline(y=1000000, color='gray', linestyle='--', alpha=0.5, label='初始本金')
        ax3.set_ylabel('金额')
        ax3.set_xlabel('时间（天）')
        ax3.set_title('做市商资产变化')
        ax3.legend()
        ax3.grid(True, alpha=0.3)
        
        # 价格分布图
        prices = np.array(self.price_history)
        ax4.hist(prices, bins=30, alpha=0.7, color='skyblue', edgecolor='black')
        ax4.axvline(x=10000, color='orange', linestyle='--', alpha=0.7, label='第一阶段目标')
        ax4.axvline(x=30000, color='red', linestyle='--', alpha=0.7, label='最终目标')
        ax4.set_xlabel('价格')
        ax4.set_ylabel('频次')
        ax4.set_title('价格分布')
        ax4.legend()
        ax4.grid(True, alpha=0.3)
        
        # 市场情绪和波动率
        if len(self.market_stats['market_sentiment']) > 0:
            sentiment = self.market_stats['market_sentiment']
            ax5.plot(sentiment, 'purple', linewidth=2, label='市场情绪')
            ax5.axhline(y=0.5, color='gray', linestyle='--', alpha=0.5, label='中性情绪')
            ax5.set_ylabel('情绪指数 (0-1)')
            ax5.set_xlabel('时间（天）')
            ax5.set_title('市场情绪变化')
            ax5.legend()
            ax5.grid(True, alpha=0.3)
        
        # 参与者类型统计
        player_types = ['normal', 'pro', 'cheater_good', 'cheater_bad']
        player_counts = [self.players[pt] for pt in player_types]
        colors = ['lightblue', 'lightgreen', 'lightyellow', 'lightcoral']
        ax6.bar(player_types, player_counts, color=colors, alpha=0.7, edgecolor='black')
        ax6.set_ylabel('数量')
        ax6.set_title('市场参与者构成')
        for i, v in enumerate(player_counts):
            ax6.text(i, v + 0.1, str(v), ha='center', va='bottom')
        
        plt.tight_layout()
        plt.show()
        
        # 绘制详细统计图
        self.plot_detailed_statistics()
        
        self.print_comprehensive_statistics()

        self.plot_market_depth()
    
    def plot_detailed_statistics(self):
        """绘制详细统计图"""
        fig, axes = plt.subplots(2, 2, figsize=(15, 10))
        ax1, ax2, ax3, ax4 = axes.flatten()
        
        # 交易量统计
        daily_trades = []
        for i in range(1, len(self.price_history)):
            # 简化计算每日交易量
            price_change = abs(self.price_history[i] - self.price_history[i-1]) / self.price_history[i-1]
            # 价格波动越大，交易量越大
            daily_volume = price_change * 1000  # 简化模型
            daily_trades.append(daily_volume)
        
        ax1.plot(daily_trades, 'orange', linewidth=2, alpha=0.7)
        ax1.set_ylabel('估算交易量')
        ax1.set_xlabel('时间（天）')
        ax1.set_title('市场交易量变化')
        ax1.grid(True, alpha=0.3)
        
        # 价格波动率
        if len(self.market_stats['price_volatility']) > 0:
            volatility = self.market_stats['price_volatility']
            ax2.plot(volatility, 'red', linewidth=1, alpha=0.7)
            ax2.set_ylabel('价格波动率')
        ax2.set_xlabel('时间（天）')
        ax2.set_title('价格波动率')
        ax2.grid(True, alpha=0.3)
        
        # 参与者财富分布
        normal_wealth = []
        pro_wealth = []
        
        for player_id, state in self.player_states.items():
            wealth = state['cash'] + state['inventory'] * self.current_price
            if state['type'] == 'normal':
                normal_wealth.append(wealth)
            elif state['type'] == 'pro':
                pro_wealth.append(wealth)
        
        ax3.hist([normal_wealth, pro_wealth], bins=20, alpha=0.7, 
                label=['普通人', '高玩'], color=['lightblue', 'lightgreen'])
        ax3.set_xlabel('财富')
        ax3.set_ylabel('人数')
        ax3.set_title('参与者财富分布')
        ax3.legend()
        ax3.grid(True, alpha=0.3)
        
        # 补货事件时间线
        if self.supply_events:
            supply_days = [event['day'] for event in self.supply_events]
            supply_quantities = [event['quantity'] for event in self.supply_events]
            
            ax4.bar(supply_days, supply_quantities, alpha=0.7, color='green')
            ax4.set_xlabel('时间（天）')
            ax4.set_ylabel('补货数量')
            ax4.set_title('补货事件时间线')
            ax4.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.show()

    def plot_market_depth(self):
        """绘制市场深度图，特别关注补货时刻"""
        if not self.market_depth_history:
            return
            
        # 查找有补货的日期
        supply_days = [event['day'] for event in self.supply_events]
        
        # 如果没有补货事件，选择最近几个时间点
        if not supply_days:
            sample_points = min(3, len(self.market_depth_history))
            sample_days = np.linspace(0, len(self.market_depth_history)-1, sample_points, dtype=int)
        else:
            # 选择补货前后各一个时间点，最多显示5个
            sample_days = []
            for day in supply_days[:3]:  # 最多显示3个补货事件的相关深度
                sample_days.extend([max(0, day-1), day, min(len(self.market_depth_history)-1, day+1)])
            sample_days = sorted(list(set(sample_days)))[:5]  # 去重并限制数量
        
        fig, axes = plt.subplots(1, len(sample_days), figsize=(15, 4))
        if len(sample_days) == 1:
            axes = [axes]
        
        for i, day in enumerate(sample_days):
            depth_data = self.market_depth_history[day]
            price = depth_data['price']
            timestamp = depth_data['timestamp']
            
            # 分离买单和卖单
            buy_orders = [o for o in depth_data['depth'] if o['type'] == 'buy']
            sell_orders = [o for o in depth_data['depth'] if o['type'] == 'sell']
            
            # 买单深度（价格从低到高）
            buy_prices = [o['price'] for o in buy_orders]
            buy_quantities = [o['quantity'] for o in buy_orders]
            
            # 卖单深度（价格从低到高）
            sell_prices = [o['price'] for o in sell_orders]
            sell_quantities = [o['quantity'] for o in sell_orders]
            
            # 判断是否是补货日
            is_supply_day = day in supply_days
            title_color = 'red' if is_supply_day else 'black'
            
            # 绘制深度图
            if buy_prices:
                axes[i].barh([p - price for p in buy_prices], buy_quantities, height=price*0.005, 
                            color='green', alpha=0.6, label='买单')
            if sell_prices:
                axes[i].barh([p - price for p in sell_prices], sell_quantities, height=price*0.005,
                            color='red', alpha=0.6, label='卖单')
            
            axes[i].axvline(x=0, color='black', linestyle='-', alpha=0.5)
            axes[i].set_xlabel('挂单数量')
            axes[i].set_ylabel('价格偏离')
            
            title = f'第{timestamp}天'
            if is_supply_day:
                title += ' (补货日)'
            axes[i].set_title(title, color=title_color)
            
            if i == 0:
                axes[i].legend()
            axes[i].grid(True, alpha=0.3)
        
        plt.suptitle('市场深度图 - 补货时刻特别关注', fontsize=14)
        plt.tight_layout()
        plt.show()
    
    def print_comprehensive_statistics(self):
        """打印全面统计信息"""
        print(f"\n=== 完整市场模拟统计 ===")
        print(f"最终价格: {self.current_price:,.0f}")
        print(f"初始本金: 1,000,000")
        print(f"最终净利润: {self.my_profit_history[-1]:,.2f}")
        print(f"最终总资产: {self.total_assets_history[-1]:,.2f}")
        print(f"总收益率: {(self.my_profit_history[-1] / 1000000) * 100:.2f}%")
        
        # 价格统计
        prices = np.array(self.price_history)
        print(f"\n--- 价格统计 ---")
        print(f"平均价格: {np.mean(prices):.0f}")
        print(f"价格中位数: {np.median(prices):.0f}")
        print(f"价格标准差: {np.std(prices):.0f}")
        print(f"最高价格: {np.max(prices):.0f}")
        print(f"最低价格: {np.min(prices):.0f}")
        
        # 市场统计
        print(f"\n--- 市场统计 ---")
        print(f"总交易次数: {self.market_stats['total_trades']}")
        print(f"总交易额: {self.market_stats['total_volume']:,.0f}")
        if len(self.market_stats['price_volatility']) > 0:
            avg_volatility = np.mean(self.market_stats['price_volatility']) * 100
            print(f"平均价格波动率: {avg_volatility:.2f}%")
        
        # 参与者统计
        print(f"\n--- 参与者统计 ---")
        player_types = ['normal', 'pro', 'cheater_good', 'cheater_bad']
        for p_type in player_types:
            count = self.players[p_type]
            players_of_type = [p for p in self.player_states.values() if p['type'] == p_type]
            if players_of_type:
                avg_trades = np.mean([p.get('trade_count', 0) for p in players_of_type])
                avg_trade_value = np.mean([p.get('total_trade_value', 0) for p in players_of_type])
                print(f"{p_type}: {count}人, 平均交易{avg_trades:.1f}次, 平均交易额{avg_trade_value:,.0f}")
        
        # 补货事件统计
        print(f"\n--- 补货事件统计 ---")
        print(f"总补货次数: {len(self.supply_events)}")
        if self.supply_events:
            total_supplied = sum(event['quantity'] for event in self.supply_events)
            print(f"总补货数量: {total_supplied}")
            for i, event in enumerate(self.supply_events):
                print(f"补货事件 {i+1}: 第{event['day']}天, 玩家{event['player']}, "
                      f"价格{event['market_price']:.0f}, 数量{event['quantity']}")
        
        # 做市阶段统计
        if 2 in self.stage_history:
            market_making_days = self.stage_history.count(2)
            print(f"\n--- 做市阶段统计 ---")
            print(f"做市阶段天数: {market_making_days}")
            print(f"阶段转换点: 第{self.stage_transitions}天")
        
        # 供应统计
        print(f"\n--- 供应统计 ---")
        print(f"平均供应量: {np.mean(self.supply_history):.1f}")
        print(f"供应量标准差: {np.std(self.supply_history):.1f}")
        print(f"最大供应量: {np.max(self.supply_history)}")
        print(f"最小供应量: {np.min(self.supply_history)}")

# 运行模拟
if __name__ == "__main__":
    simulator = MarketSimulator()
    simulator.run_simulation(days=150)
    simulator.plot_results()