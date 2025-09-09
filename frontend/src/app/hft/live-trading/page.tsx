/**
 * HFT Live Trading Interface
 * Real-time trading interface with exchange connectivity and order management
 */
'use client';

import React, { useState, useEffect } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { useMutation, useQuery } from 'react-query';
import { 
  Wifi, 
  WifiOff, 
  Play, 
  Square, 
  TrendingUp,
  TrendingDown,
  DollarSign,
  Activity,
  Settings,
  AlertTriangle,
  CheckCircle,
  Clock,
  Zap
} from 'lucide-react';
import { hftApi, ExchangeConnectionRequest, LiveOrderRequest } from '@/lib/api/hft';
import { useLiveTradingState, useHFTActions } from '@/lib/stores/hft';
import { useHFTWebSocket } from '@/lib/websocket/hft';

// Form schemas
const exchangeConnectionSchema = z.object({
  exchange_type: z.enum(['binance', 'coinbase_pro']),
  api_key: z.string().min(1, 'API key is required'),
  api_secret: z.string().min(1, 'API secret is required'),
  passphrase: z.string().optional(),
  sandbox: z.boolean(),
});

const orderFormSchema = z.object({
  exchange: z.string().min(1, 'Exchange is required'),
  symbol: z.string().min(1, 'Symbol is required'),
  side: z.enum(['buy', 'sell']),
  quantity: z.number().min(0.001, 'Minimum quantity is 0.001'),
  order_type: z.enum(['market', 'limit']),
  price: z.number().optional(),
});

type ExchangeConnectionFormData = z.infer<typeof exchangeConnectionSchema>;
type OrderFormData = z.infer<typeof orderFormSchema>;

interface MarketDataCardProps {
  symbol: string;
  data: any;
}

function MarketDataCard({ symbol, data }: MarketDataCardProps) {
  if (!data) return null;

  const priceChange = data.price_change_24h || 0;
  const priceChangePercent = data.price_change_percent_24h || 0;

  return (
    <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-4">
      <div className="flex items-center justify-between mb-2">
        <h3 className="text-lg font-semibold text-gray-900 dark:text-white">{symbol}</h3>
        <div className="flex items-center space-x-1">
          <Activity className="h-4 w-4 text-green-500" />
          <span className="text-xs text-green-600">Live</span>
        </div>
      </div>
      
      <div className="space-y-2">
        <div className="flex justify-between items-center">
          <span className="text-sm text-gray-600 dark:text-gray-400">Price</span>
          <span className="text-lg font-bold text-gray-900 dark:text-white">
            ${data.price?.toFixed(2) || '--'}
          </span>
        </div>
        
        <div className="flex justify-between items-center">
          <span className="text-sm text-gray-600 dark:text-gray-400">24h Change</span>
          <div className={`flex items-center space-x-1 ${
            priceChange >= 0 ? 'text-green-600' : 'text-red-600'
          }`}>
            {priceChange >= 0 ? <TrendingUp className="h-4 w-4" /> : <TrendingDown className="h-4 w-4" />}
            <span className="text-sm font-medium">
              {priceChangePercent.toFixed(2)}%
            </span>
          </div>
        </div>
        
        <div className="grid grid-cols-2 gap-2 text-xs">
          <div className="flex justify-between">
            <span className="text-gray-500">Bid:</span>
            <span className="font-medium">${data.bid_price?.toFixed(2) || '--'}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-gray-500">Ask:</span>
            <span className="font-medium">${data.ask_price?.toFixed(2) || '--'}</span>
          </div>
        </div>
        
        <div className="flex justify-between items-center text-xs">
          <span className="text-gray-500">Volume:</span>
          <span className="font-medium">{data.volume_24h?.toLocaleString() || '--'}</span>
        </div>
      </div>
    </div>
  );
}

interface OrderBookProps {
  symbol: string;
  data: any;
}

function OrderBook({ symbol, data }: OrderBookProps) {
  if (!data || !data.bids || !data.asks) {
    return (
      <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6 text-center">
        <p className="text-gray-500 dark:text-gray-400">No order book data available</p>
      </div>
    );
  }

  return (
    <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-4">
      <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
        Order Book - {symbol}
      </h3>
      
      <div className="grid grid-cols-2 gap-4">
        {/* Asks */}
        <div>
          <h4 className="text-sm font-medium text-red-600 mb-2">Asks</h4>
          <div className="space-y-1">
            {data.asks.slice(0, 10).map((ask: [number, number], index: number) => (
              <div key={index} className="flex justify-between text-sm">
                <span className="text-red-600">${ask[0].toFixed(2)}</span>
                <span className="text-gray-600 dark:text-gray-400">{ask[1].toFixed(4)}</span>
              </div>
            ))}
          </div>
        </div>
        
        {/* Bids */}
        <div>
          <h4 className="text-sm font-medium text-green-600 mb-2">Bids</h4>
          <div className="space-y-1">
            {data.bids.slice(0, 10).map((bid: [number, number], index: number) => (
              <div key={index} className="flex justify-between text-sm">
                <span className="text-green-600">${bid[0].toFixed(2)}</span>
                <span className="text-gray-600 dark:text-gray-400">{bid[1].toFixed(4)}</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

export default function HFTLiveTradingPage() {
  const [selectedExchange, setSelectedExchange] = useState<string>('');
  const [selectedSymbol, setSelectedSymbol] = useState<string>('BTCUSDT');
  
  const liveTradingState = useLiveTradingState();
  const { setLiveTradingState } = useHFTActions();
  const { subscribe, unsubscribe } = useHFTWebSocket();

  // Exchange connection form
  const {
    register: registerConnection,
    handleSubmit: handleConnectionSubmit,
    formState: { errors: connectionErrors }
  } = useForm<ExchangeConnectionFormData>({
    resolver: zodResolver(exchangeConnectionSchema),
    defaultValues: {
      exchange_type: 'binance',
      sandbox: true,
    }
  });

  // Order form
  const {
    register: registerOrder,
    handleSubmit: handleOrderSubmit,
    watch: watchOrder,
    formState: { errors: orderErrors }
  } = useForm<OrderFormData>({
    resolver: zodResolver(orderFormSchema),
    defaultValues: {
      exchange: '',
      symbol: 'BTCUSDT',
      side: 'buy',
      quantity: 0.001,
      order_type: 'market',
    }
  });

  const orderType = watchOrder('order_type');

  // Subscribe to real-time data
  useEffect(() => {
    subscribe?.('market_data', { symbols: [selectedSymbol] });
    subscribe?.('order_book', { symbol: selectedSymbol });
    subscribe?.('order_update');
    subscribe?.('position_update');

    return () => {
      unsubscribe?.('market_data');
      unsubscribe?.('order_book');
      unsubscribe?.('order_update');
      unsubscribe?.('position_update');
    };
  }, [subscribe, unsubscribe, selectedSymbol]);

  // Connect to exchange mutation
  const connectExchangeMutation = useMutation(
    (data: ExchangeConnectionRequest) => hftApi.exchange.connect(data),
    {
      onSuccess: (response) => {
        const exchangeName = response.data.exchange_name;
        setLiveTradingState({
          isConnected: true,
          connectedExchanges: [...liveTradingState.connectedExchanges, exchangeName],
          exchangeCredentials: {
            ...liveTradingState.exchangeCredentials,
            [exchangeName]: {
              api_key: '',
              api_secret: '',
              sandbox: response.data.sandbox,
            }
          }
        });
        setSelectedExchange(exchangeName);
      },
      onError: (error) => {
        console.error('Exchange connection failed:', error);
      }
    }
  );

  // Place order mutation
  const placeOrderMutation = useMutation(
    (data: LiveOrderRequest) => hftApi.exchange.placeOrder(data),
    {
      onSuccess: (response) => {
        setLiveTradingState({
          activeOrders: [...liveTradingState.activeOrders, response.data.order]
        });
      },
      onError: (error) => {
        console.error('Order placement failed:', error);
      }
    }
  );

  const onConnectExchange = (data: ExchangeConnectionFormData) => {
    connectExchangeMutation.mutate(data);
  };

  const onPlaceOrder = (data: OrderFormData) => {
    if (!selectedExchange) {
      alert('Please connect to an exchange first');
      return;
    }

    placeOrderMutation.mutate({
      ...data,
      exchange: selectedExchange,
    });
  };

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">
            Live Trading
          </h1>
          <p className="text-gray-600 dark:text-gray-400">
            Real-time trading with exchange connectivity
          </p>
        </div>
        
        <div className="flex items-center space-x-3">
          {liveTradingState.isConnected ? (
            <div className="flex items-center space-x-2 px-3 py-1 bg-green-50 dark:bg-green-900/20 text-green-700 dark:text-green-300 rounded-md">
              <CheckCircle className="h-4 w-4" />
              <span className="text-sm font-medium">Connected</span>
            </div>
          ) : (
            <div className="flex items-center space-x-2 px-3 py-1 bg-red-50 dark:bg-red-900/20 text-red-700 dark:text-red-300 rounded-md">
              <AlertTriangle className="h-4 w-4" />
              <span className="text-sm font-medium">Disconnected</span>
            </div>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        {/* Exchange Connection Panel */}
        <div className="lg:col-span-1">
          <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
            <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
              Exchange Connection
            </h2>
            
            <form onSubmit={handleConnectionSubmit(onConnectExchange)} className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                  Exchange
                </label>
                <select
                  {...registerConnection('exchange_type')}
                  className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 dark:bg-gray-700 dark:text-white"
                >
                  <option value="binance">Binance</option>
                  <option value="coinbase_pro">Coinbase Pro</option>
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                  API Key
                </label>
                <input
                  type="password"
                  {...registerConnection('api_key')}
                  className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 dark:bg-gray-700 dark:text-white"
                  placeholder="Enter API key"
                />
                {connectionErrors.api_key && (
                  <p className="text-red-500 text-xs mt-1">{connectionErrors.api_key.message}</p>
                )}
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                  API Secret
                </label>
                <input
                  type="password"
                  {...registerConnection('api_secret')}
                  className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 dark:bg-gray-700 dark:text-white"
                  placeholder="Enter API secret"
                />
                {connectionErrors.api_secret && (
                  <p className="text-red-500 text-xs mt-1">{connectionErrors.api_secret.message}</p>
                )}
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                  Passphrase (Coinbase Pro only)
                </label>
                <input
                  type="password"
                  {...registerConnection('passphrase')}
                  className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 dark:bg-gray-700 dark:text-white"
                  placeholder="Enter passphrase"
                />
              </div>

              <div className="flex items-center">
                <input
                  type="checkbox"
                  {...registerConnection('sandbox')}
                  className="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
                />
                <label className="ml-2 text-sm text-gray-700 dark:text-gray-300">
                  Use sandbox/testnet
                </label>
              </div>

              <button
                type="submit"
                disabled={connectExchangeMutation.isLoading}
                className="w-full px-4 py-2 bg-blue-600 hover:bg-blue-700 disabled:bg-gray-400 text-white rounded-md flex items-center justify-center space-x-2"
              >
                {connectExchangeMutation.isLoading ? (
                  <>
                    <Clock className="h-4 w-4 animate-spin" />
                    <span>Connecting...</span>
                  </>
                ) : (
                  <>
                    <Wifi className="h-4 w-4" />
                    <span>Connect</span>
                  </>
                )}
              </button>
            </form>

            {/* Connected Exchanges */}
            {liveTradingState.connectedExchanges.length > 0 && (
              <div className="mt-6 pt-4 border-t border-gray-200 dark:border-gray-600">
                <h3 className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  Connected Exchanges
                </h3>
                <div className="space-y-2">
                  {liveTradingState.connectedExchanges.map((exchange) => (
                    <div
                      key={exchange}
                      className={`flex items-center justify-between p-2 rounded-md cursor-pointer ${
                        selectedExchange === exchange
                          ? 'bg-blue-50 dark:bg-blue-900/20 text-blue-700 dark:text-blue-300'
                          : 'bg-gray-50 dark:bg-gray-700 text-gray-700 dark:text-gray-300'
                      }`}
                      onClick={() => setSelectedExchange(exchange)}
                    >
                      <span className="text-sm font-medium">{exchange}</span>
                      <CheckCircle className="h-4 w-4 text-green-500" />
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>

          {/* Order Form */}
          {selectedExchange && (
            <div className="mt-6 bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
              <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
                Place Order
              </h2>
              
              <form onSubmit={handleOrderSubmit(onPlaceOrder)} className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                    Symbol
                  </label>
                  <input
                    type="text"
                    {...registerOrder('symbol')}
                    className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 dark:bg-gray-700 dark:text-white"
                    placeholder="BTCUSDT"
                  />
                </div>

                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                      Side
                    </label>
                    <select
                      {...registerOrder('side')}
                      className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 dark:bg-gray-700 dark:text-white"
                    >
                      <option value="buy">Buy</option>
                      <option value="sell">Sell</option>
                    </select>
                  </div>
                  
                  <div>
                    <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                      Type
                    </label>
                    <select
                      {...registerOrder('order_type')}
                      className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 dark:bg-gray-700 dark:text-white"
                    >
                      <option value="market">Market</option>
                      <option value="limit">Limit</option>
                    </select>
                  </div>
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                    Quantity
                  </label>
                  <input
                    type="number"
                    step="0.001"
                    {...registerOrder('quantity', { valueAsNumber: true })}
                    className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 dark:bg-gray-700 dark:text-white"
                  />
                </div>

                {orderType === 'limit' && (
                  <div>
                    <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                      Price
                    </label>
                    <input
                      type="number"
                      step="0.01"
                      {...registerOrder('price', { valueAsNumber: true })}
                      className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 dark:bg-gray-700 dark:text-white"
                    />
                  </div>
                )}

                <button
                  type="submit"
                  disabled={placeOrderMutation.isLoading}
                  className="w-full px-4 py-2 bg-green-600 hover:bg-green-700 disabled:bg-gray-400 text-white rounded-md flex items-center justify-center space-x-2"
                >
                  {placeOrderMutation.isLoading ? (
                    <>
                      <Clock className="h-4 w-4 animate-spin" />
                      <span>Placing...</span>
                    </>
                  ) : (
                    <>
                      <Zap className="h-4 w-4" />
                      <span>Place Order</span>
                    </>
                  )}
                </button>
              </form>
            </div>
          )}
        </div>

        {/* Market Data and Order Book */}
        <div className="lg:col-span-3">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Market Data */}
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
                  Market Data
                </h2>
                <select
                  value={selectedSymbol}
                  onChange={(e) => setSelectedSymbol(e.target.value)}
                  className="px-3 py-1 border border-gray-300 dark:border-gray-600 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 dark:bg-gray-700 dark:text-white"
                >
                  <option value="BTCUSDT">BTCUSDT</option>
                  <option value="ETHUSDT">ETHUSDT</option>
                  <option value="ADAUSDT">ADAUSDT</option>
                </select>
              </div>
              
              <MarketDataCard 
                symbol={selectedSymbol} 
                data={liveTradingState.marketData[selectedSymbol]} 
              />
            </div>

            {/* Order Book */}
            <div>
              <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
                Order Book
              </h2>
              <OrderBook 
                symbol={selectedSymbol} 
                data={liveTradingState.orderBook[selectedSymbol]} 
              />
            </div>
          </div>

          {/* Active Orders */}
          <div className="mt-6 bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
            <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
              Active Orders
            </h2>
            
            {liveTradingState.activeOrders.length > 0 ? (
              <div className="overflow-x-auto">
                <table className="min-w-full divide-y divide-gray-200 dark:divide-gray-600">
                  <thead className="bg-gray-50 dark:bg-gray-700">
                    <tr>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-300 uppercase tracking-wider">
                        Symbol
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-300 uppercase tracking-wider">
                        Side
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-300 uppercase tracking-wider">
                        Quantity
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-300 uppercase tracking-wider">
                        Price
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-300 uppercase tracking-wider">
                        Status
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-300 uppercase tracking-wider">
                        Actions
                      </th>
                    </tr>
                  </thead>
                  <tbody className="bg-white dark:bg-gray-800 divide-y divide-gray-200 dark:divide-gray-600">
                    {liveTradingState.activeOrders.map((order, index) => (
                      <tr key={index}>
                        <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900 dark:text-white">
                          {order.symbol}
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500 dark:text-gray-300">
                          <span className={`px-2 py-1 rounded-full text-xs font-medium ${
                            order.side === 'buy' ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'
                          }`}>
                            {order.side}
                          </span>
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500 dark:text-gray-300">
                          {order.quantity}
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500 dark:text-gray-300">
                          ${order.price?.toFixed(2) || 'Market'}
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500 dark:text-gray-300">
                          <span className="px-2 py-1 rounded-full text-xs font-medium bg-yellow-100 text-yellow-800">
                            {order.status}
                          </span>
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500 dark:text-gray-300">
                          <button className="text-red-600 hover:text-red-900">
                            Cancel
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="text-center py-8">
                <Activity className="h-12 w-12 text-gray-400 mx-auto mb-4" />
                <p className="text-gray-500 dark:text-gray-400">No active orders</p>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
