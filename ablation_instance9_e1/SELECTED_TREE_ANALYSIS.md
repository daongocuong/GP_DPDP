# Selected trees

## r06

Hash `47747697604f5e583cdb8455bd46f83d98f581f31761b7b1cb8abe1220980aef`; first appearance (8, 5); occurrences [(8, 5), (9, 0)]; depth/nodes 5/23; unique Train rank 1.

Expression: `(((delta_tardiness_seconds * delta_tardiness_seconds) - (new_order_slack_seconds + min_residual_capacity)) - ((new_order_slack_seconds + (0.783 - (delta_tardiness_seconds + delta_tardiness_seconds))) / (((delta_tardiness_seconds - delta_waiting_seconds) * min_residual_capacity) - delta_distance_km)))`

AST:
```json
{
  "op": "-",
  "args": [
    {
      "op": "-",
      "args": [
        {
          "op": "*",
          "args": [
            {
              "feature": "delta_tardiness_seconds"
            },
            {
              "feature": "delta_tardiness_seconds"
            }
          ]
        },
        {
          "op": "+",
          "args": [
            {
              "feature": "new_order_slack_seconds"
            },
            {
              "feature": "min_residual_capacity"
            }
          ]
        }
      ]
    },
    {
      "op": "/",
      "args": [
        {
          "op": "+",
          "args": [
            {
              "feature": "new_order_slack_seconds"
            },
            {
              "op": "-",
              "args": [
                {
                  "const": 0.783
                },
                {
                  "op": "+",
                  "args": [
                    {
                      "feature": "delta_tardiness_seconds"
                    },
                    {
                      "feature": "delta_tardiness_seconds"
                    }
                  ]
                }
              ]
            }
          ]
        },
        {
          "op": "-",
          "args": [
            {
              "op": "*",
              "args": [
                {
                  "op": "-",
                  "args": [
                    {
                      "feature": "delta_tardiness_seconds"
                    },
                    {
                      "feature": "delta_waiting_seconds"
                    }
                  ]
                },
                {
                  "feature": "min_residual_capacity"
                }
              ]
            },
            {
              "feature": "delta_distance_km"
            }
          ]
        }
      ]
    }
  ]
}
```

train: J=42994.74888888888888888888889; components={'total_distance_km': '779.3', 'total_score': '42994.74888888888888888888889', 'total_tardiness_seconds': '15422.0'}; evidence `D:\LA\dvrpsim\gp_runs\dpdp_100_orders_pop100_g10_seed42_r06\rollouts\train\47747697604f5e583cdb8455bd46f83d98f581f31761b7b1cb8abe1220980aef\rollout_summary.json`.

validation: J=14190.61555555555555555555556; components={'total_distance_km': '300.3', 'total_score': '14190.61555555555555555555556', 'total_tardiness_seconds': '5087.0'}; evidence `D:\LA\dvrpsim\gp_runs\dpdp_100_orders_pop100_g10_seed42_r06\rollouts\validation\47747697604f5e583cdb8455bd46f83d98f581f31761b7b1cb8abe1220980aef\rollout_summary.json`.

test: J=72.72; components={'total_distance_km': '363.6', 'total_score': '72.72', 'total_tardiness_seconds': '0'}; evidence `D:\LA\dvrpsim\gp_runs\dpdp_100_orders_pop100_g10_seed42_r06\rollouts\test\47747697604f5e583cdb8455bd46f83d98f581f31761b7b1cb8abe1220980aef\rollout_summary.json`.

## r05

Hash `0e70bd75e9d508bbeae3d9cfa464f2b5ab284ab3542511cde89480fd1935903e`; first appearance (7, 75); occurrences [(7, 75), (8, 0), (8, 52), (9, 0), (9, 85)]; depth/nodes 7/19; unique Train rank 1.

Expression: `(delta_tardiness_seconds + (((delta_tardiness_seconds + (delta_distance_km + min_residual_capacity)) - (delta_distance_km - (delta_distance_km / ((delta_tardiness_seconds + 0.157) + min_residual_capacity)))) / new_order_slack_seconds))`

AST:
```json
{
  "op": "+",
  "args": [
    {
      "feature": "delta_tardiness_seconds"
    },
    {
      "op": "/",
      "args": [
        {
          "op": "-",
          "args": [
            {
              "op": "+",
              "args": [
                {
                  "feature": "delta_tardiness_seconds"
                },
                {
                  "op": "+",
                  "args": [
                    {
                      "feature": "delta_distance_km"
                    },
                    {
                      "feature": "min_residual_capacity"
                    }
                  ]
                }
              ]
            },
            {
              "op": "-",
              "args": [
                {
                  "feature": "delta_distance_km"
                },
                {
                  "op": "/",
                  "args": [
                    {
                      "feature": "delta_distance_km"
                    },
                    {
                      "op": "+",
                      "args": [
                        {
                          "op": "+",
                          "args": [
                            {
                              "feature": "delta_tardiness_seconds"
                            },
                            {
                              "const": 0.157
                            }
                          ]
                        },
                        {
                          "feature": "min_residual_capacity"
                        }
                      ]
                    }
                  ]
                }
              ]
            }
          ]
        },
        {
          "feature": "new_order_slack_seconds"
        }
      ]
    }
  ]
}
```

train: J=340793.5711111111111111111111; components={'total_distance_km': '912.3', 'total_score': '340793.5711111111111111111111', 'total_tardiness_seconds': '122620.0'}; evidence `D:\LA\dvrpsim\gp_runs\dpdp_100_orders_pop100_train75_no_validation_depth8_seed42_r05\rollouts\train\0e70bd75e9d508bbeae3d9cfa464f2b5ab284ab3542511cde89480fd1935903e\rollout_summary.json`.

test: J=14151.75777777777777777777778; components={'total_distance_km': '369.9', 'total_score': '14151.75777777777777777777778', 'total_tardiness_seconds': '5068.0'}; evidence `D:\LA\dvrpsim\gp_runs\dpdp_100_orders_pop100_train75_no_validation_depth8_seed42_r05\rollouts\test\0e70bd75e9d508bbeae3d9cfa464f2b5ab284ab3542511cde89480fd1935903e\rollout_summary.json`.
