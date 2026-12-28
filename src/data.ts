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
export type View='exterior'|'wire'|'flow'
export interface FlowStep{name:string,text:string,rich:boolean,point:[number,number,number],yaw:number}
// yaw is the camera angle, in degrees, that shows each step best.
export const flowSteps:FlowStep[]=[
 {name:'Veins from the body',text:'Oxygen-poor blood returns from the body through large veins. Blood from the lower body also arrives here through the inferior vena cava, which is not modelled.',rich:false,point:[-.59,.91,.34],yaw:-20},
 {name:'Right atrium',text:'The right atrium fills, then squeezes blood down through the tricuspid valve.',rich:false,point:[-.66,.02,.06],yaw:-40},
 {name:'Right ventricle',text:'The right ventricle fills. When it contracts, the tricuspid valve closes so blood cannot go back.',rich:false,point:[-.27,-.75,.53],yaw:-8},
 {name:'Pulmonary arteries',text:'Blood leaves through the pulmonary valve and travels to the lungs, where it picks up oxygen.',rich:false,point:[.41,.87,.33],yaw:15},
 {name:'Pulmonary veins',text:'Oxygen-rich blood comes back from the lungs. These are the only adult veins that carry oxygen-rich blood.',rich:true,point:[.8,.55,-.46],yaw:158},
 {name:'Left atrium',text:'The left atrium collects blood from the lungs and passes it down through the mitral valve.',rich:true,point:[.43,.28,-.2],yaw:75},
 {name:'Left ventricle',text:'The strongest chamber. It contracts at the same time as the right ventricle and drives blood toward the aorta.',rich:true,point:[.52,-.75,0],yaw:40},
 {name:'Aorta',text:'Blood passes the aortic valve into the aorta, which carries it to the head, arms and the rest of the body.',rich:true,point:[.05,1.23,.29],yaw:10}]
// Parts of the opened heart. Mesh names are the CUT_ material names in heart-cut.glb.
export const heartCut={system:'Inside the heart',description:'The front is removed to show the four chambers, their walls and the valves between them.',parts:[
 part('Right atrium','The upper right chamber, with a thin wall.','Collects oxygen-poor blood from the body and passes it through the tricuspid valve.',['RightAtrium'],[-.74,.06,.05]),
 part('Right ventricle','The lower right chamber.','Pumps blood the short distance to the lungs, so its wall is thinner than the left side.',['RightVentricle'],[-.46,-.98,-.05]),
 part('Left atrium','The upper left chamber.','Collects oxygen-rich blood from the lungs and passes it through the mitral valve.',['LeftAtrium'],[.62,.14,-.1]),
 part('Left ventricle','The lower left chamber, with the thickest wall.','Pumps blood around the whole body, which takes much more force than reaching the lungs.',['LeftVentricle'],[.5,-1.1,-.1]),
 part('Septum','The muscular wall between the two ventricles.','Keeps oxygen-poor and oxygen-rich blood apart and helps both ventricles squeeze.',['Septum'],[.06,-.9,.15]),
 part('Heart valves','Four one-way doors.','Open to let blood through, then close to stop it flowing back.',['Tricuspid','Mitral','Aortic','PulmonaryValve'],[.53,-.36,0],[
  part('Tricuspid valve','Three leaflets between the right atrium and right ventricle.','Fine cords tie the leaflets to small muscles in the ventricle, so they cannot flip backward.',['Tricuspid'],[-.5,-.4,0]),
  part('Mitral valve','Two leaflets between the left atrium and left ventricle.','Closes when the left ventricle squeezes. Cords and papillary muscles hold it in place.',['Mitral'],[.53,-.36,0]),
  part('Aortic valve','Three pocket-shaped cusps at the start of the aorta.','Stops blood in the aorta from falling back into the left ventricle.',['Aortic'],[.03,.1,.08]),
  part('Pulmonary valve','Three pocket-shaped cusps at the start of the pulmonary trunk.','Stops blood from returning to the right ventricle.',['PulmonaryValve'],[.17,.4,.48])])
]}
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

