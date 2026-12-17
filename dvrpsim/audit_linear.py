"""Independent audit speedup: pre-group observed items; preserve all assertions."""
import inspect

def install():
    import dpdp_v3_independent_audit as a
    src=inspect.getsource(a.inspect_plan)
    old="""    for order,demand in demands.items():
        ids={i for i in event['items'] if items[i]['original_id']==order}
        if demand<=capacity and ids:
            need(not (ids & pending and ids-pending),f'ORDER_SPLIT {order}')"""
    new="""    by_order={}
    for i in event['items']:
        by_order.setdefault(items[i]['original_id'],set()).add(i)
    for order,demand in demands.items():
        ids=by_order.get(order)
        if demand<=capacity and ids:
            need(not (ids & pending and ids-pending),f'ORDER_SPLIT {order}')"""
    assert src.count(old)==1;src=src.replace(old,new)
    # Equivalent running Decimal load: original quantities are positive quarters.
    old="        stack=list(state['carrying'])\n        visits="
    new="        stack=list(state['carrying'])\n        load=sum((items[i]['quantity'] for i in stack),Decimal(0))\n        visits="
    assert src.count(old)==1;src=src.replace(old,new)
    old="                        stack.pop(); done.add(item)"
    assert src.count(old)==1;src=src.replace(old,"                        stack.pop(); done.add(item); load-=items[item]['quantity']")
    old="                        batch(item,(vehicle,step)); picked.add(item); owner[item]=vehicle; stack.append(item)"
    assert src.count(old)==1;src=src.replace(old,old+"; load+=items[item]['quantity']")
    old="                    need(sum((items[i]['quantity'] for i in stack),Decimal(0))<=capacity,f'CAPACITY {vehicle}')"
    assert src.count(old)==1;src=src.replace(old,"                    need(load<=capacity,f'CAPACITY {vehicle}')")
    exec(compile(src,'<linear_independent_audit>','exec'),a.__dict__)
