export type Organ = 'Heart'|'Eye'
export const organs=['Heart','Brain','Lungs','Liver','Kidneys','Eye','Stomach','Pancreas']
export interface Part {
 name:string
 description:string
 fn:string
 meshes:string[]
 point:[number,number,number]
 sections?:Part[]
}
function part(name:string,description:string,fn:string,meshes:string[],point:Part['point'],sections?:Part[]):Part{
 return {name,description,fn,meshes,point,sections}
}
export const info:Record<Organ,{system:string,description:string,parts:Part[]}>={
 Heart:{system:'Cardiovascular system',description:'The heart pumps blood through the lungs and the rest of the body.',parts:[
 part('Aorta','The largest artery in the body.','Carries oxygen-rich blood from the left ventricle to the body.',['ascending','arch','descending'],[.13,1.29,.33],[
 part('Ascending aorta','The first segment of the aorta.','Carries blood upward from the left ventricle and supplies the coronary arteries.',['ascending'],[-.12,.97,.56]),
 part('Aortic arch','The curved portion of the aorta.','Its branches supply the head, neck and upper limbs.',['arch'],[.22,1.42,.19]),
 part('Descending aorta','The downward course of the aorta.','Supplies the chest and abdomen as it travels down the body. Only its upper portion is shown.',['descending'],[.43,1,-.64])]),
 part('Pulmonary trunk','The large vessel leaving the right ventricle.','Carries oxygen-poor blood toward the lungs through the pulmonary arteries.',['trunk'],[.35,.7,.65]),
 part('Right atrium','An upper chamber of the heart.','Receives oxygen-poor blood from the body and passes it to the right ventricle.',['RightAtrium'],[-.76,.24,.77]),
 part('Left ventricle','A muscular lower chamber of the heart.','Pumps oxygen-rich blood into the aorta.',['left'],[.64,-1.04,.63])
 ]},
 Eye:{system:'Visual system',description:'The eye focuses light on the retina, where cells convert it into signals for the brain.',parts:[
 part('Iris','The colored ring around the pupil.','Changes the size of the pupil to control how much light enters the eye.',['Iris','Pupillary','Limbus'],[-.84,.22,.2]),
 part('Lens','A transparent structure behind the iris.','Changes shape to focus light onto the retina.',['Crystalline'],[-.61,.06,.36]),
 part('Retina','The light-sensitive lining inside the eye.','Converts light into electrical signals that travel to the brain.',['Retina','Fovea','Arterial','Venous','Optic disc','Physiologic'],[.35,.45,-.64]),
 part('Optic nerve','The nerve connecting the eye and brain.','Carries signals from the retina to the brain.',['Dural','Nerve','Longitudinal'],[1.72,-.2,-.33])
 ]}
}

