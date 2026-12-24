'use strict';
// Additional robustness check for a primary alert. This never changes
// the underlying score, the alerts, or the primary denominator.
const reference=require('./temporal-reference.json');
function temporal(b,domain){
  const ref=b.check;
  if(domain!=='physics'||!ref?.above||!ref.role||ref.role!==b.role||
     b.clipped||!b.eligible||b.transferred||!Number.isFinite(b.raw))return null;
  const item=reference[ref.role]?.[b.engine]?.[ref.budget];
  if(!item||item.baseline!==ref.threshold||item.threshold<item.baseline||
     !item.current[1]||item.current[1]!==item.augmented[1]||
     item.augmented[0]>item.current[0])return null;
  return {...item,role:ref.role,method:b.engine,budget:ref.budget,above:b.raw>item.threshold,
    state:item.threshold===item.baseline?'unchanged':b.raw>item.threshold?'above-both':'only-primary'};
}
module.exports={temporal};
