import type {AssetType,RrgInstrument} from '../types/rrg';

export function replaceCheckedType(previous:ReadonlySet<string>,catalog:Pick<RrgInstrument,'id'|'assetType'>[],type:AssetType,ids:string[]){
 const types=new Map(catalog.map(item=>[item.id,item.assetType]));
 return new Set([...previous].filter(id=>types.has(id)&&types.get(id)!==type).concat(ids));
}

export function toggleCheckedView(previous:ReadonlySet<string>,visible:string[],checked:boolean){
 const result=new Set(previous);
 for(const id of visible){if(checked)result.add(id);else result.delete(id);}
 return result;
}
